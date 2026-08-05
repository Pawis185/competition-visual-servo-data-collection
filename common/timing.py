from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TimestampRecord:
    source_timestamp: float | None
    receive_timestamp: float
    monotonic_timestamp: float
    frame_id: str
    sequence_id: int
    payload_size: int = 0

def capture_timestamp(source_timestamp: float | None, frame_id: str, sequence_id: int,
                      payload_size: int = 0) -> TimestampRecord:
    return TimestampRecord(source_timestamp, time.time(), time.monotonic(), frame_id,
                           sequence_id, payload_size)

class TimestampIndex:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.path.open("a", encoding="utf-8")
        self.count = 0
        self._last: float | None = None
        self.monotonic = True

    def append(self, record: TimestampRecord, **extra: Any) -> None:
        if self._last is not None and record.monotonic_timestamp < self._last:
            self.monotonic = False
        self._last = record.monotonic_timestamp
        row = asdict(record)
        row.update(extra)
        self._file.write(json.dumps(row, sort_keys=True) + "\n")
        self._file.flush()
        self.count += 1

    def close(self) -> None:
        if not self._file.closed:
            self._file.flush()
            self._file.close()

    def __enter__(self) -> TimestampIndex:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
