from __future__ import annotations

import json
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common.schema import EVENT_TYPES, MANIFEST_FIELDS


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

def git_head(cwd: Path) -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True,
                            text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else "uncommitted"

def reserve_episode(root: str | Path) -> Path:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for index in range(1, 1_000_000):
        candidate = root / f"episode_{index:06d}"
        try:
            candidate.mkdir()
            return candidate
        except FileExistsError:
            continue
    raise RuntimeError("episode namespace exhausted")

def ensure_disk_space(path: Path, required_bytes: int) -> None:
    free = shutil.disk_usage(path).free
    if free < required_bytes:
        raise OSError(f"insufficient disk space: required={required_bytes}, free={free}")

class EpisodeManager:
    def __init__(self, output_root: str | Path, robot_model: str, task: str,
                 operator: str = "unknown", min_free_bytes: int = 64 * 1024 * 1024) -> None:
        root = Path(output_root)
        root.mkdir(parents=True, exist_ok=True)
        ensure_disk_space(root, min_free_bytes)
        self.path = reserve_episode(root)
        (self.path / "videos").mkdir()
        (self.path / "calibration").mkdir()
        self.events_path = self.path / "events.jsonl"
        self.start_mono = time.monotonic()
        self.closed = False
        self.manifest: dict[str, Any] = {
            "robot_model": robot_model, "software_version": "0.1.0",
            "collector_git_head": git_head(Path(__file__).resolve().parents[1]),
            "start_time": utc_now(), "end_time": None, "task": task, "operator": operator,
            "topic_types": {}, "resolved_topics": {}, "video_encoders": {},
            "data_rates": {}, "dropped_frames": {}, "missing_streams": [],
            "clock_source": "source+system+monotonic", "validation_status": "IN_PROGRESS",
        }
        self._write_json("manifest.json", self.manifest)
        self._write_json("resolved_topics.yaml", {})
        self._write_json("calibration/calibration_manifest.json",
                         {"available": False, "reason": "not supplied"})
        self.event("EPISODE_START")

    def _write_json(self, relative: str, value: Any) -> None:
        target = self.path / relative
        temp = target.with_suffix(target.suffix + ".tmp")
        temp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temp.replace(target)

    def event(self, event_type: str, **fields: Any) -> None:
        if event_type not in EVENT_TYPES:
            raise ValueError(f"unsupported event: {event_type}")
        row = {"event": event_type, "receive_timestamp": time.time(),
               "monotonic_timestamp": time.monotonic(), **fields}
        with self.events_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, sort_keys=True) + "\n")

    def stop(self, report: dict[str, Any] | None = None, interrupted: bool = False) -> Path:
        if self.closed:
            return self.path
        self.event("EPISODE_END", interrupted=interrupted)
        self.manifest["end_time"] = utc_now()
        self.manifest["duration_seconds"] = time.monotonic() - self.start_mono
        report = report or {"status": "PASS", "checks": {}}
        self.manifest["validation_status"] = report.get("status", "FAIL")
        missing = MANIFEST_FIELDS - self.manifest.keys()
        if missing:
            report = {"status": "FAIL", "checks": report.get("checks", {}),
                      "missing": sorted(missing)}
            self.manifest["validation_status"] = "FAIL"
        self._write_json("validation_report.json", report)
        self._write_json("manifest.json", self.manifest)
        self.closed = True
        return self.path
