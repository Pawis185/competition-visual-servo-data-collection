#!/usr/bin/env bash
set -euo pipefail
pid_file=".a2_recorder.pid"
if [[ "$#" -gt 0 ]]; then pid_file="$1"; fi
if [[ ! -f "$pid_file" ]]; then
  echo "No recorder PID file: $pid_file" >&2
  exit 2
fi
pid="$(<"$pid_file")"
kill -INT "$pid"
