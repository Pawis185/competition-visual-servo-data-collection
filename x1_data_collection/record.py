from __future__ import annotations

import argparse
import json
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
sys.path.insert(0, str(ROOT))

from data_collection.collection_config import CollectionConfig  # noqa: E402


def legacy_config() -> CollectionConfig:
    config = CollectionConfig()
    config.slave_joint_names = [
        "left_arm_joint_states", "right_arm_joint_states", "lift_joint_states",
        "left_gripper_joint_states", "right_gripper_joint_states", "head_joint_states",
    ]
    config.enable_head_rgb_stream = True
    config.enable_left_arm_rgb_stream = True
    config.enable_right_arm_rgb_stream = True
    config.enable_left_arm_end_pose = True
    config.enable_right_arm_end_pose = True
    config.enable_odometry = True
    config.enable_chassis_imu = True
    return config

def config_for(profile: str, enable_depth_points: bool) -> CollectionConfig:
    if profile == "competition_vs":
        return CollectionConfig.competition_vs(enable_depth_points)
    return legacy_config()

def record_hardware(args: argparse.Namespace, config: CollectionConfig) -> None:
    from data_collection.data_collector import DataCollector
    from x2robot import connect

    from x1_data_collection.tools.x1_finalize import finalize_legacy_episode
    from x1_data_collection.tools.x1_validate_episode import validate_x1_episode
    from x1_data_collection.tools.x1_video import encode_episode_rgb

    robot = connect(f"x2://{args.server}")
    print(f"Connected: {robot.get_robot_model()}")
    competition = args.profile == "competition_vs"
    collector = DataCollector(
        robot=robot, output_dir=args.out, target_hz=args.hz, collection_config=config,
        image_quality=95, downsample_joint_states=True,
        use_video_storage=not competition, video_codec="XVID",
    )

    def finish() -> None:
        if not collector.is_recording:
            return
        info = collector.stop_recording()
        if not info:
            return
        video = {}
        if competition and args.video_codec.lower() in {"h265", "hevc", "auto"}:
            video = encode_episode_rgb(info["episode_dir"], args.hz)
            if video.get("encoder") is None:
                print("WARNING:", video.get("status"))
        episode = finalize_legacy_episode(info["episode_dir"], args.task, config, video)
        report = validate_x1_episode(episode)
        print(json.dumps(report, indent=2, sort_keys=True))

    interrupted = False
    def handle_interrupt(*_: object) -> None:
        nonlocal interrupted
        interrupted = True
    signal.signal(signal.SIGINT, handle_interrupt)

    if args.duration > 0:
        collector.start_recording(task=args.task)
        deadline = time.monotonic() + args.duration
        while time.monotonic() < deadline and not interrupted:
            time.sleep(0.2)
        finish()
        return

    while not interrupted:
        input(f"Episode {collector.episode_count}: Enter to START...")
        collector.start_recording(task=args.task)
        input("Recording: Enter to STOP...")
        finish()
        if input("Continue? [y/N] ").strip().lower() != "y":
            break

def main() -> int:
    parser = argparse.ArgumentParser(description="X1 reference collector with competition profile")
    parser.add_argument("--server", default="localhost:50051")
    parser.add_argument("--out", default="./collected_data")
    parser.add_argument("--hz", type=float, default=30.0)
    parser.add_argument("--task", default="pull the door")
    parser.add_argument("--profile", choices=("legacy", "competition_vs"), default="legacy")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--duration", type=float, default=0)
    parser.add_argument("--video-codec", default="XVID")
    parser.add_argument("--enable-depth-points", action="store_true")
    args = parser.parse_args()
    config = config_for(args.profile, args.enable_depth_points)
    if args.dry_run:
        print(json.dumps(config.__dict__, indent=2, sort_keys=True))
        return 0
    if args.mock:
        from x1_data_collection.tools.x1_mock_robot import create_mock_episode
        print(create_mock_episode(args.out, args.task))
        return 0
    record_hardware(args, config)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
