from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


def finalize_legacy_episode(path: str | Path, task: str, config: object,
                            video_result: dict | None = None) -> Path:
    root = Path(path)
    data = json.loads((root / "episode.json").read_text(encoding="utf-8"))
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=False).stdout.strip() or "uncommitted"
    enabled = config.get_enabled_sensors()
    manifest = {
        "robot_model": data.get("model", "X1 Pro"),
        "software_version": "sdk_robot external",
        "collector_git_head": head,
        "start_time": data.get("timestamp", datetime.now(timezone.utc).isoformat()),
        "end_time": datetime.now(timezone.utc).isoformat(),
        "task": task,
        "operator": "unknown",
        "topic_types": {},
        "resolved_topics": {name: "x2robot_sdk_stream" for name in enabled},
        "video_encoders": video_result or {},
        "data_rates": {},
        "dropped_frames": {},
        "missing_streams": [],
        "clock_source": "sdk_header+system+monotonic",
        "validation_status": "PENDING_VALIDATION",
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                       encoding="utf-8")
    (root / "resolved_topics.yaml").write_text(
        json.dumps(manifest["resolved_topics"], indent=2) + "\n", encoding="utf-8"
    )
    if not (root / "events.jsonl").exists():
        now = time.time()
        (root / "events.jsonl").write_text(
            json.dumps({"event": "EPISODE_START", "receive_timestamp": now}) + "\n"
            + json.dumps({"event": "EPISODE_END", "receive_timestamp": time.time()}) + "\n",
            encoding="utf-8",
        )
    calibration = root / "calibration"
    calibration.mkdir(exist_ok=True)
    (calibration / "calibration_manifest.json").write_text(
        json.dumps({"available": False, "reason": "not supplied"}) + "\n", encoding="utf-8"
    )
    return root
