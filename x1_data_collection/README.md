# X1 Pro collector upgrade

This directory is based on Creater618/data-collection. The original modules, conversion tools,
visualizer, and legacy default profile remain. The new competition profile is opt-in.

Dry-run configuration:

    python3 x1_data_collection/record.py --profile competition_vs --dry-run

Read-only preflight:

    ./x1_data_collection/scripts/x1_preflight.sh --server 192.168.36.246:50051 --duration 10

Mock episode:

    python3 x1_data_collection/record.py --profile competition_vs --mock --out ./episodes/x1

Record:

    ./x1_data_collection/scripts/x1_record_competition.sh --server 192.168.36.246:50051 --out /path/to/data --task cabinet_scene_2

Depth is stored as 16-bit PNG or lossless NumPy data and is never sent through an ordinary
video codec. H.265 RGB encoding prefers NVENC, then libx265, and retains original frames with
a warning when unavailable.
