import json
from collections.abc import Iterable
from pathlib import Path


def write_mock_mcap(path: str | Path, records: Iterable[dict]) -> int:
    from mcap.writer import Writer
    target = Path(path)
    count = 0
    with target.open("wb") as stream:
        writer = Writer(stream)
        writer.start()
        schema_id = writer.register_schema("competition.mock.Json", "jsonschema",
                                           json.dumps({"type": "object"}).encode())
        channel_id = writer.register_channel("/mock/robot", "json", schema_id=schema_id)
        for count, record in enumerate(records, start=1):
            stamp = int(float(record["timestamp"]) * 1_000_000_000)
            writer.add_message(channel_id, stamp, json.dumps(record).encode(),
                               publish_time=stamp, sequence=count - 1)
        writer.finish()
    return count

def read_mcap_count(path: str | Path) -> int:
    from mcap.reader import make_reader
    with Path(path).open("rb") as stream:
        return sum(1 for _ in make_reader(stream).iter_messages())
