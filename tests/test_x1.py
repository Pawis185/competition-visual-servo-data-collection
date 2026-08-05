import json

from x1_data_collection.data_collection.collection_config import CollectionConfig
from x1_data_collection.tools.x1_mock_robot import create_mock_episode
from x1_data_collection.tools.x1_validate_episode import validate_x1_episode
from x1_data_collection.tools.x1_video import select_h265_encoder


def test_legacy_defaults_unchanged():
    config = CollectionConfig()
    assert config.enable_head_rgb_stream is False
    assert config.enable_depth_points is False

def test_competition_profile_complete_and_expensive_streams_off():
    config = CollectionConfig.competition_vs()
    assert config.slave_joint_names == [
        "left_arm_joint_states", "right_arm_joint_states", "lift_joint_states",
        "left_gripper_joint_states", "right_gripper_joint_states", "head_joint_states",
    ]
    for field in (
        "enable_head_rgb_stream", "enable_head_depth_stream", "enable_left_arm_rgb_stream",
        "enable_right_arm_rgb_stream", "enable_left_arm_end_pose",
        "enable_right_arm_end_pose", "enable_master_arm_data", "enable_wrench_ext_world",
        "enable_wrench_ext_local", "enable_left_gripper_position",
        "enable_right_gripper_position", "enable_odometry", "enable_chassis_imu",
    ):
        assert getattr(config, field) is True
    for field in (
        "enable_depth_points", "enable_laser_scan", "enable_tof_sensors",
        "enable_ultrasonic_sensors",
    ):
        assert getattr(config, field) is False

def test_x1_mock_episode_and_validation(tmp_path):
    episode = create_mock_episode(tmp_path, frames=5)
    report = validate_x1_episode(episode)
    assert report["status"] == "PASS"
    data = json.loads((episode / "episode.json").read_text())
    assert len(data["frames"]) == 5
    assert data["depth"]["encoding"] == "16UC1"
    assert all(frame["receive_timestamp"] for frame in data["frames"])
    assert (episode / "depth/frame_000000.pgm").read_bytes().startswith(b"P5")

def test_h265_encoder_selection_never_raises():
    encoder, status = select_h265_encoder()
    assert encoder in {None, "hevc_nvenc", "libx265"}
    assert status
