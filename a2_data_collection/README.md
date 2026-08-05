# A2 Ultra collector

This recorder never commands robot motion. It records ROS 2 topics to MCAP and writes the
three required native H.265 payloads directly to independent Annex-B files. Unknown messages
and RosMsgWrapper payloads remain raw in MCAP; protobuf is not guessed.

Preflight:

    ./a2_data_collection/scripts/a2_preflight.sh --duration 10

Mock:

    python3 -m a2_data_collection.a2_recorder.episode_manager --mock

Scene 2:

    ./a2_data_collection/scripts/a2_record_episode.sh --output /path/to/data --task cabinet_scene_2 --operator unknown

Scene 3 changes task to cabinet_scene_3. Stop an interactive recording with Ctrl+C. A missing
head stream always fails preflight; hand streams require explicit allow flags to be optional.
