from __future__ import annotations

import argparse
import importlib
from pathlib import Path
from typing import Any

from common.timing import TimestampIndex, capture_timestamp

KNOWN_TYPES = {
    "foxglove_msgs/msg/CompressedVideo",
    "sensor_msgs/msg/CompressedImage",
}

def stamp_to_float(stamp: Any) -> float | None:
    if stamp is None:
        return None
    sec = getattr(stamp, "sec", None)
    nanosec = getattr(stamp, "nanosec", None)
    if sec is None:
        return None
    return float(sec) + float(nanosec or 0) / 1_000_000_000

def extract_payload(message: Any, message_type: str) -> tuple[bytes | None, float | None, str, str]:
    if message_type not in KNOWN_TYPES:
        status = (
            "requires_official_protobuf"
            if message_type == "ros2_plugin_proto/msg/RosMsgWrapper"
            else "unsupported_type"
        )
        return None, None, "", status
    data = bytes(getattr(message, "data", b""))
    header = getattr(message, "header", None)
    source = stamp_to_float(getattr(header, "stamp", None))
    frame_id = str(getattr(header, "frame_id", ""))
    fmt = str(getattr(message, "format", "")).lower()
    if not data:
        return None, source, frame_id, "empty_payload"
    if fmt and not any(token in fmt for token in ("h265", "hevc")):
        return None, source, frame_id, "encoding_not_h265"
    return data, source, frame_id, "native_h265"

class NativeH265Writer:
    def __init__(self, output: str | Path, stream_name: str) -> None:
        self.path = Path(output)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = self.path.open("ab")
        self.index = TimestampIndex(
            self.path.with_name(f"{stream_name}.timestamps.jsonl")
        )
        self.sequence = 0
        self.saved_frames = 0
        self.source_frames = 0
        self.decode_or_remux_status = "native_h265_passthrough"

    def write(self, payload: bytes, source_timestamp: float | None, frame_id: str = "") -> None:
        self.source_frames += 1
        if not payload:
            return
        self.stream.write(payload)
        self.stream.flush()
        record = capture_timestamp(source_timestamp, frame_id, self.sequence, len(payload))
        self.index.append(record, codec="hevc", storage="annex_b_passthrough")
        self.sequence += 1
        self.saved_frames += 1

    def close(self) -> dict:
        self.stream.flush()
        self.stream.close()
        self.index.close()
        return {
            "source_frames": self.source_frames,
            "saved_frames": self.saved_frames,
            "dropped_frames": self.source_frames - self.saved_frames,
            "timestamps_monotonic": self.index.monotonic,
            "decode_or_remux_status": self.decode_or_remux_status,
        }

def import_message_type(type_name: str) -> type:
    package, kind, name = type_name.split("/")
    return getattr(importlib.import_module(f"{package}.{kind}"), name)

def main() -> int:
    parser = argparse.ArgumentParser(description="Save one known native H.265 ROS2 stream")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--message-type", choices=sorted(KNOWN_TYPES), required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--stream-name", required=True)
    args = parser.parse_args()
    try:
        import rclpy
    except ImportError:
        print("ROS2 Python runtime unavailable")
        return 2
    writer = NativeH265Writer(args.output, args.stream_name)
    rclpy.init()
    node = rclpy.create_node(f"a2_h265_{args.stream_name}")
    message_type = import_message_type(args.message_type)
    def callback(message: Any) -> None:
        payload, source, frame_id, status = extract_payload(message, args.message_type)
        writer.source_frames += 1
        if payload is not None:
            writer.source_frames -= 1
            writer.write(payload, source, frame_id)
        else:
            writer.decode_or_remux_status = status
    node.create_subscription(message_type, args.topic, callback, 10)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        writer.close()
        node.destroy_node()
        rclpy.shutdown()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
