#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$repo"
exec python3 x1_data_collection/record.py --profile competition_vs --video-codec h265 "$@"
