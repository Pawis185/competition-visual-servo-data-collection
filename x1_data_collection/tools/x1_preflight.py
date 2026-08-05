from __future__ import annotations

import argparse
import json
import tempfile
import time
from pathlib import Path

from x1_data_collection.data_collection.collection_config import CollectionConfig


def disk_speed(path: Path) -> float:
    target = path / ".x1_preflight_io"
    payload = b"0" * (4 * 1024 * 1024)
    started = time.monotonic()
    with target.open("wb") as stream:
        stream.write(payload)
        stream.flush()
    elapsed = max(time.monotonic() - started, 0.000001)
    target.unlink()
    return len(payload) / elapsed / 1024 / 1024

def mock_report(path: Path, duration: float) -> dict:
    config = CollectionConfig.competition_vs()
    return {
        "status": "PASS", "mode": "mock", "sdk_connection": True,
        "robot_model": "X1 Pro MOCK", "duration": duration,
        "enabled_streams": config.get_enabled_sensors(),
        "array_dimensions": {"arm": 7, "gripper": 1, "head": 2},
        "timestamps": {"source": True, "receive": True, "monotonic": True},
        "frequency_hz": {name: 30.0 for name in config.get_enabled_sensors()},
        "camera_frames": True, "velocity_effort_nonempty": True,
        "wrench_fields_valid": True, "disk_mib_s": disk_speed(path),
        "robot_control_commands_sent": False,
    }

def hardware_report(server: str, path: Path, duration: float) -> dict:
    from x2robot import connect

    from x1_data_collection.data_collection.data_collector import DataCollector
    robot = connect(f"x2://{server}")
    model = robot.get_robot_model()
    config = CollectionConfig.competition_vs()
    with tempfile.TemporaryDirectory(dir=path) as temporary:
        collector = DataCollector(
            robot, output_dir=temporary, target_hz=30, collection_config=config,
            use_video_storage=False,
        )
        collector.start_recording(task="read_only_preflight")
        time.sleep(duration)
        info = collector.stop_recording()
        frames = int(info.get("num_frames", 0)) if info else 0
        stats = dict(collector.stats)
    frequencies = {
        key.removesuffix("_count"): value / duration
        for key, value in stats.items() if key.endswith("_count")
    }
    missing = [name for name in config.get_enabled_sensors() if frequencies.get(name, 0) <= 0]
    return {
        "status": "PASS" if frames > 0 and not missing else "FAIL",
        "mode": "hardware", "sdk_connection": True, "robot_model": model,
        "duration": duration, "frames": frames, "frequency_hz": frequencies,
        "missing_streams": missing, "disk_mib_s": disk_speed(path),
        "robot_control_commands_sent": False,
        "notes": "velocity/effort, wrench fields and camera dimensions are rechecked by validator",
    }

def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only X1 preflight; never commands motion")
    parser.add_argument("--server", default="localhost:50051")
    parser.add_argument("--duration", type=float, default=10.0)
    parser.add_argument("--out", default=".")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    path = Path(args.out).resolve()
    path.mkdir(parents=True, exist_ok=True)
    try:
        report = (
            mock_report(path, args.duration)
            if args.mock else hardware_report(args.server, path, args.duration)
        )
    except Exception as exc:
        report = {"status": "FAIL", "error": str(exc), "robot_control_commands_sent": False}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 2

if __name__ == "__main__":
    raise SystemExit(main())
