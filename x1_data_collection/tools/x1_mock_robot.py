from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

from common.episode import EpisodeManager
from common.timing import TimestampIndex, capture_timestamp
from x1_data_collection.tools.x1_validate_episode import validate_x1_episode

STREAMS = (
    "head_rgb", "head_depth", "left_arm_rgb", "right_arm_rgb",
    "left_arm_joint_states", "right_arm_joint_states", "lift_joint_states",
    "left_gripper_joint_states", "right_gripper_joint_states", "head_joint_states",
    "left_arm_end_pose", "right_arm_end_pose", "master_arm_data",
    "wrench_ext_world", "wrench_ext_local", "left_gripper_position",
    "right_gripper_position", "odometry", "chassis_imu",
)

def write_pgm16(path: Path, width: int, height: int, value: int) -> None:
    header = f"P5\n{width} {height}\n65535\n".encode()
    pixels = b"".join(struct.pack(">H", value) for _ in range(width * height))
    path.write_bytes(header + pixels)

def create_mock_episode(output: str | Path, task: str = "cabinet_scene_2",
                        frames: int = 8) -> Path:
    episode = EpisodeManager(output, "X1 Pro MOCK", task, "mock", min_free_bytes=1)
    depth_dir = episode.path / "depth"
    depth_dir.mkdir()
    base = 1_700_000_000.0
    rows = []
    for sequence in range(frames):
        source = base + sequence / 30
        depth_name = f"depth/frame_{sequence:06d}.pgm"
        write_pgm16(episode.path / depth_name, 4, 3, 1000 + sequence)
        rows.append({
            "frame_id": sequence,
            "sequence_id": sequence,
            "source_timestamp": source,
            "receive_timestamp": source + 0.002,
            "monotonic_timestamp": 10.0 + sequence / 30,
            "images": {"head_depth": depth_name},
            "operator_master_state": {
                "left_joint": [0.1] * 7, "right_joint": [0.2] * 7,
                "left_end_pose": [0, 0, 0, 0, 0, 0, 1],
                "right_end_pose": [0, 0, 0, 0, 0, 0, 1],
                "trigger": [0.4, 0.5],
            },
            "action": {
                "left_arm_actions": [0.11] * 7, "right_arm_actions": [0.21] * 7,
                "left_gripper_command": 0.3, "right_gripper_command": 0.4,
            },
            "observation": {
                "left_arm_joint_states": {"positions": [0.1] * 7,
                    "velocities": [0.01] * 7, "efforts": [0.2] * 7},
                "right_arm_joint_states": {"positions": [0.2] * 7,
                    "velocities": [0.01] * 7, "efforts": [0.2] * 7},
                "left_gripper_position": 0.29, "right_gripper_position": 0.39,
                "wrench_ext_world": [1, 2, 3, 0.1, 0.2, 0.3],
                "wrench_ext_local": [1, 2, 3, 0.1, 0.2, 0.3],
            },
        })
    data = {
        "robot_model": "X1 Pro MOCK", "task": task, "frames": rows,
        "depth": {"encoding": "16UC1", "width": 4, "height": 3,
                  "depth_scale": 0.001, "invalid_depth_value": 0},
        "wrench_metadata": {"coordinate_frame": ["world", "wrist_local"],
                            "unit": "N,Nm", "sensor_available": True,
                            "zero_calibrated": False},
        "enabled_streams": list(STREAMS),
    }
    (episode.path / "episode.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    payload = b"\x00\x00\x00\x01\x40\x01mock-hevc"
    for name in ("head_rgb", "left_arm_rgb", "right_arm_rgb"):
        video = episode.path / "videos" / f"{name}.h265"
        index = TimestampIndex(episode.path / "videos" / f"{name}.timestamps.jsonl")
        with video.open("wb") as stream:
            for sequence in range(frames):
                frame = payload + bytes([sequence])
                stream.write(frame)
                index.append(capture_timestamp(base + sequence / 30, name, sequence, len(frame)))
        index.close()
    episode.manifest["resolved_topics"] = {name: "mock" for name in STREAMS}
    episode.manifest["video_encoders"] = {
        name: "mock_native_h265" for name in ("head_rgb", "left_arm_rgb", "right_arm_rgb")
    }
    episode.stop({"status": "PENDING_VALIDATION", "checks": {}})
    report = validate_x1_episode(episode.path)
    episode.manifest["validation_status"] = report["status"]
    (episode.path / "manifest.json").write_text(
        json.dumps(episode.manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return episode.path

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="./episodes/x1")
    parser.add_argument("--task", default="cabinet_scene_2")
    parser.add_argument("--frames", type=int, default=8)
    args = parser.parse_args()
    print(create_mock_episode(args.out, args.task, args.frames))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
