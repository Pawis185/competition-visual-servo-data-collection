import json

import pytest

from common.episode import EpisodeManager, ensure_disk_space
from common.validation import validate_episode


def test_episode_names_do_not_overwrite(tmp_path):
    first = EpisodeManager(tmp_path, "mock", "cabinet_scene_2", min_free_bytes=1)
    second = EpisodeManager(tmp_path, "mock", "cabinet_scene_2", min_free_bytes=1)
    assert first.path.name == "episode_000001"
    assert second.path.name == "episode_000002"
    first.stop()
    second.stop(interrupted=True)

def test_interrupted_stop_is_recoverable(tmp_path):
    episode = EpisodeManager(tmp_path, "mock", "task", min_free_bytes=1)
    path = episode.stop(interrupted=True)
    events = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
    assert events[-1]["event"] == "EPISODE_END"
    assert events[-1]["interrupted"] is True
    assert (path / "manifest.json").is_file()
    assert (path / "validation_report.json").is_file()

def test_insufficient_disk_fails_safely(tmp_path):
    with pytest.raises(OSError, match="insufficient disk space"):
        ensure_disk_space(tmp_path, 10**30)

def test_validation_fail_for_incomplete_episode(tmp_path):
    assert validate_episode(tmp_path)["status"] == "FAIL"
