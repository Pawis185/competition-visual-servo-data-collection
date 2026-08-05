import json
from pathlib import Path

from common.schema import MANIFEST_FIELDS


def jsonl_count(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as stream:
        return sum(1 for line in stream if line.strip())

def timestamps_monotonic(path: Path) -> bool:
    previous = None
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            value = json.loads(line)["monotonic_timestamp"]
            if previous is not None and value < previous:
                return False
            previous = value
    return True

def validate_episode(path: str | Path, require_mcap: bool = True) -> dict:
    root = Path(path)
    checks = {
        "manifest": (root / "manifest.json").is_file(),
        "events": (root / "events.jsonl").is_file(),
        "resolved_topics": (root / "resolved_topics.yaml").is_file(),
        "calibration": (root / "calibration/calibration_manifest.json").is_file(),
    }
    if require_mcap:
        checks["robot_mcap"] = (root / "robot.mcap").is_file()
    if checks["manifest"]:
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        checks["manifest_schema"] = not (MANIFEST_FIELDS - manifest.keys())
    return {"status": "PASS" if all(checks.values()) else "FAIL", "checks": checks}
