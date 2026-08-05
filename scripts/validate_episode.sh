#!/usr/bin/env bash
set -euo pipefail
robot="$1"
episode="$2"
case "$robot" in
  x1) exec python3 -m x1_data_collection.tools.x1_validate_episode "$episode" ;;
  a2) exec python3 -c "from a2_data_collection.a2_recorder.validator import validate_a2_episode; import json,sys; print(json.dumps(validate_a2_episode(sys.argv[1]), indent=2))" "$episode" ;;
  *) echo "robot must be x1 or a2" >&2; exit 2 ;;
esac
