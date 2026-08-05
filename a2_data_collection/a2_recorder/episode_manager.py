from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import yaml

from a2_data_collection.a2_recorder.h265_video_recorder import NativeH265Writer
from a2_data_collection.a2_recorder.rosbag_manager import RosbagManager
from a2_data_collection.a2_recorder.topic_probe import VIDEO_TOPICS, evaluate, probe_topics
from a2_data_collection.a2_recorder.validator import validate_a2_episode
from common.episode import EpisodeManager
from common.mcap_io import write_mock_mcap
from common.schema import VIDEO_STREAMS

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "a2_data_collection/configs/a2_ultra_v2_1.yaml"
QOS = ROOT / "a2_data_collection/configs/qos_overrides.yaml"

def load_config() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))

def mock_episode(output: str | Path, task: str, operator: str, frames: int = 8) -> Path:
    episode = EpisodeManager(output, "A2 Ultra v2.1 MOCK", task, operator, min_free_bytes=1)
    config = load_config()
    episode.manifest["resolved_topics"] = {
        name: item["topic"] for name, item in config["required_video_topics"].items()
    }
    episode.manifest["topic_types"] = {
        topic: "mock/NativeH265" for topic in episode.manifest["resolved_topics"].values()
    }
    payload = b"\x00\x00\x00\x01\x40\x01\x0c\x01mock-hevc"
    for name in VIDEO_STREAMS:
        writer = NativeH265Writer(episode.path / "videos" / f"{name}.h265", name)
        for sequence in range(frames):
            writer.write(payload + bytes([sequence]), 1_700_000_000.0 + sequence / 30, name)
        episode.manifest["video_encoders"][name] = writer.close()
    records = [
        {
            "timestamp": 1_700_000_000.0 + sequence / 30,
            "depth": {"encoding": "16UC1", "width": 4, "height": 3, "step": 8,
                      "frame_id": "head_depth", "values": [1000 + sequence] * 12},
            "joint_state": {"position": [sequence / 10] * 14,
                            "velocity": [0.1] * 14, "effort": [0.2] * 14},
            "command": {"position": [(sequence + 1) / 10] * 14},
            "tf": {"parent": "base_link", "child": "hand_left"},
            "tf_static": {"parent": "base_link", "child": "head_camera"},
            "waist_wrapper": {"decode_status": "unavailable", "raw_preserved": True},
        }
        for sequence in range(frames)
    ]
    write_mock_mcap(episode.path / "robot.mcap", records)
    episode.manifest["depth"] = {
        "encoding": "16UC1", "width": 4, "height": 3, "step": 8,
        "camera_frame": "head_depth", "depth_scale": 0.001,
        "invalid_depth_value": 0,
    }
    (episode.path / "resolved_topics.yaml").write_text(
        yaml.safe_dump(episode.manifest["resolved_topics"], sort_keys=True), encoding="utf-8"
    )
    episode.stop({"status": "PENDING_VALIDATION", "checks": {}})
    report = validate_a2_episode(episode.path, expected_frames=frames)
    episode.manifest["validation_status"] = report["status"]
    (episode.path / "manifest.json").write_text(
        json.dumps(episode.manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return episode.path

def hardware_episode(args: argparse.Namespace) -> Path:
    report = evaluate(probe_topics(args.preflight_duration),
                      args.allow_missing_hand_left, args.allow_missing_hand_right)
    if report["status"] != "PASS":
        raise RuntimeError("A2 preflight failed: " + "; ".join(report["failures"]))
    episode = EpisodeManager(args.output, "A2 Ultra v2.1", args.task, args.operator)
    episode.manifest["resolved_topics"] = VIDEO_TOPICS
    episode.manifest["topic_types"] = {
        topic: item["message_type"] for topic, item in report["topics"].items()
    }
    depth = report["topics"]["/aima/hal/rgbd_camera/head_front/depth"]
    episode.manifest["depth"] = {
        "encoding": depth["encoding"], "width": depth["width"],
        "height": depth["height"], "step": depth["step"],
        "camera_frame": depth["frame_id"], "depth_scale": None,
        "invalid_depth_value": None,
    }
    (episode.path / "resolved_topics.yaml").write_text(
        yaml.safe_dump(report["topics"], sort_keys=True), encoding="utf-8"
    )
    bag = RosbagManager(episode.path, QOS)
    video_processes = []
    pid_file = ROOT / ".a2_recorder.pid"
    pid_file.write_text(str(os.getpid()) + "\n", encoding="utf-8")
    try:
        bag.start()
        for name, topic in VIDEO_TOPICS.items():
            msg_type = report["topics"][topic]["message_type"]
            if msg_type not in {
                "foxglove_msgs/msg/CompressedVideo", "sensor_msgs/msg/CompressedImage"
            }:
                continue
            video_processes.append(subprocess.Popen([
                sys.executable, "-m", "a2_data_collection.a2_recorder.h265_video_recorder",
                "--topic", topic, "--message-type", msg_type,
                "--output", str(episode.path / "videos" / f"{name}.h265"),
                "--stream-name", name,
            ]))
        deadline = time.monotonic() + args.duration if args.duration else None
        while deadline is None or time.monotonic() < deadline:
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        bag.stop()
        for process in video_processes:
            process.send_signal(signal.SIGINT)
            process.wait(timeout=20)
        pid_file.unlink(missing_ok=True)
    episode.stop({"status": "PENDING_VALIDATION", "checks": {}})
    validate_a2_episode(episode.path)
    return episode.path

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="./episodes/a2")
    parser.add_argument("--task", default="cabinet_scene_2")
    parser.add_argument("--operator", default="unknown")
    parser.add_argument("--duration", type=float, default=0)
    parser.add_argument("--preflight-duration", type=float, default=10)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--mock-frames", type=int, default=8)
    parser.add_argument("--allow-missing-hand-left", action="store_true")
    parser.add_argument("--allow-missing-hand-right", action="store_true")
    args = parser.parse_args()
    path = (mock_episode(args.output, args.task, args.operator, args.mock_frames)
            if args.mock else hardware_episode(args))
    print(path)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
