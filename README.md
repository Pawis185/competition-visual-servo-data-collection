# Competition visual-servo data collection

Unified X1 Pro and A2 Ultra repository. The collectors record data only and never command
robot motion. Hardware validation is intentionally pending.

## Install offline tools

    python3 -m venv .venv
    .venv/bin/python -m pip install -e '.[dev]'

## X1

    ./x1_data_collection/scripts/x1_preflight.sh --server 192.168.36.246:50051 --duration 10
    ./x1_data_collection/scripts/x1_record_competition.sh --server 192.168.36.246:50051 --out /path/to/x1 --task cabinet_scene_2
    ./x1_data_collection/scripts/x1_record_competition.sh --server 192.168.36.246:50051 --out /path/to/x1 --task cabinet_scene_3
    python3 -m x1_data_collection.tools.x1_validate_episode /path/to/episode_000001

## A2

    ./a2_data_collection/scripts/a2_preflight.sh --duration 10
    ./a2_data_collection/scripts/a2_record_episode.sh --output /path/to/a2 --task cabinet_scene_2 --operator unknown
    ./a2_data_collection/scripts/a2_record_episode.sh --output /path/to/a2 --task cabinet_scene_3 --operator unknown
    python3 -m a2_data_collection.a2_recorder.validator /path/to/episode_000001

Stop interactive collectors with Ctrl+C. Copy completed data with a local removable disk or an
operator-approved transfer command; never copy a live episode. Verify validation_report.json
is PASS before transfer.

Troubleshooting: run preflight first; inspect resolved_topics.yaml; confirm free disk space;
check ffmpeg encoders with ffmpeg -encoders; on A2 source the ROS 2 Humble and vendor message
packages; on X1 verify the external sdk_robot/x2robot version. Never replace missing topics
silently and never infer protobuf payload layouts from topic names.
