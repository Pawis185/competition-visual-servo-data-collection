#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$repo"
exec python3 -m x1_data_collection.tools.x1_preflight "$@"
