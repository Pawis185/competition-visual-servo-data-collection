import json
import shutil
from pathlib import Path

import pytest
import yaml

from a2_data_collection.a2_recorder.episode_manager import mock_episode
from a2_data_collection.a2_recorder.h265_video_recorder import NativeH265Writer
from a2_data_collection.a2_recorder.topic_probe import (
    REQUIRED_MCAP_TOPICS,
    VIDEO_TOPICS,
    evaluate,
    parse_topic_list,
    probe_topics,
)
from a2_data_collection.a2_recorder.validator import validate_a2_episode
from a2_data_collection.a2_recorder.waist_decoder import decode_waist

ROOT = Path(__file__).resolve().parents[2]

def test_config_has_exact_three_videos_and_no_chest():
    config = yaml.safe_load(
        (ROOT / "a2_data_collection/configs/a2_ultra_v2_1.yaml").read_text()
    )
    assert {value["topic"] for value in config["required_video_topics"].values()} == set(
        VIDEO_TOPICS.values()
    )
    assert set(config["required_mcap_topics"]) == set(REQUIRED_MCAP_TOPICS)
    for path in (ROOT / "a2_data_collection").rglob("*"):
        if path.is_file() and path.suffix in {".py", ".yaml", ".md", ".sh", ".toml"}:
            assert ("chest" + "_") not in path.read_text(encoding="utf-8")

def test_topic_list_and_missing_required_video_fail():
    types = parse_topic_list(
        "/aima/hal/rgbd_camera/head_front/color/h265 [sensor_msgs/msg/CompressedImage]\n"
        "/tf [tf2_msgs/msg/TFMessage]\n"
    )
    report = evaluate(probe_topics(1, types))
    assert report["status"] == "FAIL"
    assert any("hand_left" in failure for failure in report["failures"])

def test_hand_stream_can_be_explicitly_allowed_but_head_cannot():
    types = {topic: "sensor_msgs/msg/CompressedImage" for topic in VIDEO_TOPICS.values()}
    types.update({topic: "mock/Type" for topic in REQUIRED_MCAP_TOPICS})
    del types[VIDEO_TOPICS["hand_left"]]
    assert evaluate(probe_topics(1, types), allow_left=True)["status"] == "PASS"
    del types[VIDEO_TOPICS["head_front"]]
    assert evaluate(probe_topics(1, types), allow_left=True)["status"] == "FAIL"

def test_native_h265_is_not_reencoded_and_timestamps_match(tmp_path):
    payload = b"\x00\x00\x00\x01\x40\x01payload"
    writer = NativeH265Writer(tmp_path / "head_front.h265", "head_front")
    for index in range(4):
        writer.write(payload + bytes([index]), 100.0 + index, "head")
    report = writer.close()
    expected = b"".join(payload + bytes([index]) for index in range(4))
    assert (tmp_path / "head_front.h265").read_bytes() == expected
    assert report["saved_frames"] == 4
    assert len((tmp_path / "head_front.timestamps.jsonl").read_text().splitlines()) == 4

def test_missing_one_writer_does_not_stop_other_data(tmp_path):
    writer = NativeH265Writer(tmp_path / "head_front.h265", "head_front")
    writer.write(b"\x00\x00\x00\x01data", 1.0)
    assert writer.close()["saved_frames"] == 1

def test_a2_mock_episode_mcap_and_validation(tmp_path):
    episode = mock_episode(tmp_path, "cabinet_scene_3", "tester", frames=6)
    report = validate_a2_episode(episode, expected_frames=6)
    assert report["status"] == "PASS"
    assert all(report[f"{name}_h265"]["saved_frames"] == 6 for name in VIDEO_TOPICS)
    assert json.loads((episode / "manifest.json").read_text())["validation_status"] == "PASS"

def test_waist_wrapper_is_not_guessed():
    assert decode_waist(b"opaque")["decode_status"] == "unavailable"
    result = decode_waist(b"opaque", lambda payload: {"size": len(payload)})
    assert result["decode_status"] == "decoded"

@pytest.mark.ros2
@pytest.mark.skipif(shutil.which("ros2") is None, reason="ROS 2 Humble unavailable")
def test_ros2_cli_available():
    assert shutil.which("ros2")
