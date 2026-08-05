from __future__ import annotations

import argparse
import json
from pathlib import Path

from common.validation import validate_episode


def validate_x1_episode(path: str | Path) -> dict:
    root = Path(path)
    base = validate_episode(root, require_mcap=False)
    checks = dict(base["checks"])
    episode_file = root / "episode.json"
    checks["episode_json"] = episode_file.is_file()
    if episode_file.is_file():
        data = json.loads(episode_file.read_text(encoding="utf-8"))
        frames = data.get("frames", [])
        checks["frames"] = bool(frames)
        checks["three_clocks"] = bool(frames) and all(
            all(key in frame for key in (
                "source_timestamp", "receive_timestamp", "monotonic_timestamp"
            )) for frame in frames
        )
        checks["master_command_state"] = bool(frames) and all(
            "operator_master_state" in frame and "action" in frame and "observation" in frame
            for frame in frames
        )
        depth = data.get("depth", {})
        checks["lossless_depth"] = (
            depth.get("encoding") in {"16UC1", "32FC1", "npy", "npz"}
            and depth.get("width", 0) > 0 and depth.get("height", 0) > 0
            and "depth_scale" in depth
        )
        wrench = data.get("wrench_metadata", {})
        checks["wrench_metadata"] = all(
            key in wrench for key in (
                "coordinate_frame", "unit", "sensor_available", "zero_calibrated"
            )
        )
    report = {"status": "PASS" if all(checks.values()) else "FAIL", "checks": checks}
    (root / "validation_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    args = parser.parse_args()
    report = validate_x1_episode(args.episode)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 2

if __name__ == "__main__":
    raise SystemExit(main())
