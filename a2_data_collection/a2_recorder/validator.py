from __future__ import annotations

import json
from pathlib import Path

from common.mcap_io import read_mcap_count
from common.schema import VIDEO_STREAMS
from common.validation import jsonl_count, timestamps_monotonic, validate_episode


def validate_a2_episode(path: str | Path, expected_frames: int | None = None) -> dict:
    root = Path(path)
    base = validate_episode(root)
    streams = {}
    for name in VIDEO_STREAMS:
        video = root / "videos" / f"{name}.h265"
        index = root / "videos" / f"{name}.timestamps.jsonl"
        saved = jsonl_count(index)
        available = video.is_file() and video.stat().st_size > 0
        streams[f"{name}_h265"] = {
            "available": available,
            "message_type": "mock/NativeH265" if expected_frames is not None else "unverified",
            "source_frames": expected_frames if expected_frames is not None else saved,
            "saved_frames": saved,
            "dropped_frames": max(0, (expected_frames or saved) - saved),
            "timestamps_monotonic": index.is_file() and timestamps_monotonic(index),
            "decode_or_remux_status": "native_h265_passthrough" if available else "unavailable",
        }
    checks = dict(base["checks"])
    checks["video_streams"] = all(
        item["available"] and item["timestamps_monotonic"]
        and (expected_frames is None or item["saved_frames"] == expected_frames)
        for item in streams.values()
    )
    try:
        checks["mcap_readable"] = read_mcap_count(root / "robot.mcap") > 0
    except Exception:
        checks["mcap_readable"] = False
    report = {"status": "PASS" if all(checks.values()) else "FAIL",
              "checks": checks, **streams}
    (root / "validation_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report

def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    args = parser.parse_args()
    report = validate_a2_episode(args.episode)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
