from common.mcap_io import read_mcap_count, write_mock_mcap


def test_mcap_round_trip(tmp_path):
    path = tmp_path / "robot.mcap"
    records = [{"timestamp": 100.0 + index, "value": index} for index in range(4)]
    assert write_mock_mcap(path, records) == 4
    assert read_mcap_count(path) == 4
