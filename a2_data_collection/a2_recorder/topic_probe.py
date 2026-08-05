from __future__ import annotations

import argparse
import importlib
import json
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass
from typing import Any

VIDEO_TOPICS = {
    "head_front": "/aima/hal/rgbd_camera/head_front/color/h265",
    "hand_left": "/aima/hal/rgbd_camera/hand_left/color/h265",
    "hand_right": "/aima/hal/rgbd_camera/hand_right/color/h265",
}
REQUIRED_MCAP_TOPICS = (
    "/aima/hal/rgbd_camera/head_front/depth",
    "/motion/control/arm_joint_state",
    "/motion/control/hand_joint_state",
    "/motion/control/neck_joint_state",
    "/motion/control/waist_state",
    "/motion/control/arm_joint_command",
    "/motion/control/hand_joint_command",
    "/motion/control/neck_joint_command",
    "/tf",
    "/tf_static",
)
COMPATIBLE_VIDEO_TYPES = {
    "foxglove_msgs/msg/CompressedVideo",
    "sensor_msgs/msg/CompressedImage",
    "ros2_plugin_proto/msg/RosMsgWrapper",
}

@dataclass
class ProbeResult:
    topic: str
    available: bool
    message_type: str | None = None
    publisher_count: int = 0
    qos: str | None = None
    message_count: int = 0
    frequency_hz: float = 0.0
    payload_nonempty: bool | None = None
    header_stamp: bool | None = None
    encoding_verified: bool = False
    decode_status: str = "unavailable"
    encoding: str = ""
    width: int = 0
    height: int = 0
    step: int = 0
    frame_id: str = ""

def parse_topic_list(output: str) -> dict[str, str]:
    result = {}
    for line in output.splitlines():
        line = line.strip()
        if line and " [" in line and line.endswith("]"):
            topic, types = line.split(" [", 1)
            result[topic] = types[:-1].split(",")[0].strip()
    return result

def run(command: list[str], timeout: float = 10.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)

def import_message_type(type_name: str) -> type:
    package, kind, name = type_name.split("/")
    return getattr(importlib.import_module(f"{package}.{kind}"), name)

def source_stamp(message: Any) -> bool:
    header = getattr(message, "header", None)
    stamp = getattr(header, "stamp", None)
    if stamp is None:
        stamp = getattr(message, "timestamp", None)
    return stamp is not None

def sample_topics(topic_types: dict[str, str], duration: float) -> dict[str, dict]:
    try:
        import rclpy
        from rclpy.qos import (
            DurabilityPolicy,
            QoSProfile,
            ReliabilityPolicy,
            qos_profile_sensor_data,
        )
    except ImportError:
        return {}
    samples = {
        topic: {"count": 0, "payload_nonempty": None, "header_stamp": None,
                "encoding_verified": False, "encoding": "", "width": 0,
                "height": 0, "step": 0, "frame_id": ""}
        for topic in topic_types
    }
    rclpy.init()
    node = rclpy.create_node("a2_data_collection_preflight")
    subscriptions = []
    for topic, type_name in topic_types.items():
        try:
            message_class = import_message_type(type_name)
        except (ImportError, AttributeError, ValueError):
            continue
        qos = qos_profile_sensor_data
        if topic == "/tf_static":
            qos = QoSProfile(
                depth=1,
                reliability=ReliabilityPolicy.RELIABLE,
                durability=DurabilityPolicy.TRANSIENT_LOCAL,
            )
        def callback(message: Any, selected: str = topic) -> None:
            item = samples[selected]
            item["count"] += 1
            item["header_stamp"] = source_stamp(message)
            payload = getattr(message, "data", None)
            if payload is not None:
                item["payload_nonempty"] = len(payload) > 0
            header = getattr(message, "header", None)
            item["encoding"] = str(getattr(message, "encoding", ""))
            item["width"] = int(getattr(message, "width", 0))
            item["height"] = int(getattr(message, "height", 0))
            item["step"] = int(getattr(message, "step", 0))
            item["frame_id"] = str(getattr(header, "frame_id", ""))
            fmt = str(getattr(message, "format", "")).lower()
            item["encoding_verified"] = any(token in fmt for token in ("h265", "hevc"))
        subscriptions.append(node.create_subscription(message_class, topic, callback, qos))
    deadline = time.monotonic() + duration
    try:
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=min(0.1, deadline - time.monotonic()))
    finally:
        node.destroy_node()
        rclpy.shutdown()
    return samples

def probe_topics(duration: float = 10.0, topic_types: dict[str, str] | None = None) -> dict:
    live = topic_types is None
    if topic_types is None:
        if shutil.which("ros2") is None:
            return {"status": "FAIL", "reason": "ros2 unavailable", "topics": {}, "sampled": False}
        listed = run(["ros2", "topic", "list", "-t"])
        if listed.returncode:
            return {
                "status": "FAIL", "reason": listed.stderr.strip(),
                "topics": {}, "sampled": False,
            }
        topic_types = parse_topic_list(listed.stdout)
    selected = {
        topic: topic_types[topic]
        for topic in (*VIDEO_TOPICS.values(), *REQUIRED_MCAP_TOPICS)
        if topic in topic_types
    }
    samples = sample_topics(selected, duration) if live else {}
    results: dict[str, dict] = {}
    for topic in (*VIDEO_TOPICS.values(), *REQUIRED_MCAP_TOPICS):
        msg_type = topic_types.get(topic)
        result = ProbeResult(topic=topic, available=msg_type is not None, message_type=msg_type)
        if msg_type and live:
            info = run(["ros2", "topic", "info", "-v", topic])
            result.qos = info.stdout
            for line in info.stdout.splitlines():
                if "Publisher count:" in line:
                    result.publisher_count = int(line.split(":")[-1].strip())
            sample = samples.get(topic, {})
            result.message_count = int(sample.get("count", 0))
            result.frequency_hz = result.message_count / duration
            result.payload_nonempty = sample.get("payload_nonempty")
            result.header_stamp = sample.get("header_stamp")
            result.encoding_verified = bool(sample.get("encoding_verified"))
            result.encoding = str(sample.get("encoding", ""))
            result.width = int(sample.get("width", 0))
            result.height = int(sample.get("height", 0))
            result.step = int(sample.get("step", 0))
            result.frame_id = str(sample.get("frame_id", ""))
        if msg_type in COMPATIBLE_VIDEO_TYPES:
            result.decode_status = (
                "requires_official_protobuf"
                if msg_type == "ros2_plugin_proto/msg/RosMsgWrapper"
                else "known_compressed_message"
            )
        elif msg_type:
            result.decode_status = "unsupported_type"
        results[topic] = asdict(result)
    return {"status": "PASS", "duration": duration, "topics": results, "sampled": live}

def evaluate(report: dict, allow_left: bool = False, allow_right: bool = False) -> dict:
    failures = []
    topics = report.get("topics", {})
    for name, topic in VIDEO_TOPICS.items():
        allowed = (name == "hand_left" and allow_left) or (name == "hand_right" and allow_right)
        item = topics.get(topic, {})
        if not item.get("available") and not allowed:
            failures.append(f"missing required video: {topic}")
        if report.get("sampled") and not allowed:
            if item.get("publisher_count", 0) < 1:
                failures.append(f"no publisher: {topic}")
            if item.get("message_count", 0) < 1:
                failures.append(f"no messages: {topic}")
            if item.get("payload_nonempty") is not True:
                failures.append(f"empty payload: {topic}")
            if item.get("header_stamp") is not True:
                failures.append(f"missing source stamp: {topic}")
            if item.get("encoding_verified") is not True:
                failures.append(f"H.265 encoding not verified: {topic}")
    for topic in REQUIRED_MCAP_TOPICS:
        item = topics.get(topic, {})
        if not item.get("available"):
            failures.append(f"missing required MCAP topic: {topic}")
        elif report.get("sampled") and item.get("message_count", 0) < 1:
            failures.append(f"no messages: {topic}")
    report["failures"] = failures
    report["status"] = "FAIL" if failures else report.get("status", "PASS")
    return report

def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only A2 topic preflight")
    parser.add_argument("--duration", type=float, default=10.0)
    parser.add_argument("--allow-missing-hand-left", action="store_true")
    parser.add_argument("--allow-missing-hand-right", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    started = time.monotonic()
    report = evaluate(
        probe_topics(args.duration),
        args.allow_missing_hand_left,
        args.allow_missing_hand_right,
    )
    report["elapsed"] = time.monotonic() - started
    payload = json.dumps(report, indent=2, sort_keys=True)
    print(payload)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 2

if __name__ == "__main__":
    raise SystemExit(main())
