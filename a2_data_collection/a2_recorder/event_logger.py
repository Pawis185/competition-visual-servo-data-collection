from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from common.schema import EVENT_TYPES


def append_event(path: str | Path, event: str, **fields: object) -> None:
    if event not in EVENT_TYPES:
        raise ValueError(f"unsupported event: {event}")
    row = {"event": event, "receive_timestamp": time.time(),
           "monotonic_timestamp": time.monotonic(), **fields}
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("episode")
    parser.add_argument("event", choices=sorted(EVENT_TYPES))
    parser.add_argument("--note", default="")
    args = parser.parse_args()
    append_event(Path(args.episode) / "events.jsonl", args.event, note=args.note)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
