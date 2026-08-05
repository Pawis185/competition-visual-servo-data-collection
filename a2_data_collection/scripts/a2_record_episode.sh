#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$repo"
exec python3 -m a2_data_collection.a2_recorder.episode_manager "$@"
