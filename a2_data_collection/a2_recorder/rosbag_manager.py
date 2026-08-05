from __future__ import annotations

import shutil
import signal
import subprocess
from pathlib import Path

from a2_data_collection.a2_recorder.topic_probe import REQUIRED_MCAP_TOPICS, VIDEO_TOPICS
from common.mcap_io import write_mock_mcap


class RosbagManager:
    def __init__(self, episode: str | Path, qos_path: str | Path) -> None:
        self.episode = Path(episode)
        self.qos_path = Path(qos_path)
        self.process: subprocess.Popen | None = None

    def command(self) -> list[str]:
        topics = [*REQUIRED_MCAP_TOPICS, *VIDEO_TOPICS.values(), "/body_drive/imu/data"]
        return [
            "ros2", "bag", "record", "--storage", "mcap",
            "--output", str(self.episode / "robot"),
            "--qos-profile-overrides-path", str(self.qos_path), *topics,
        ]

    def start(self) -> None:
        self.process = subprocess.Popen(self.command())

    def stop(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.send_signal(signal.SIGINT)
            self.process.wait(timeout=30)
        bag_dir = self.episode / "robot"
        parts = list(bag_dir.glob("*.mcap")) if bag_dir.exists() else []
        if len(parts) == 1:
            shutil.move(str(parts[0]), self.episode / "robot.mcap")

    def write_mock(self, records: list[dict]) -> int:
        return write_mock_mcap(self.episode / "robot.mcap", records)
