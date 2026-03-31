#!/usr/bin/env bash
set -euo pipefail

PID_FILE=".helper.pid"

if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  echo "already running: PID $(cat "$PID_FILE")"
  exit 0
fi

nohup python3 app.py --auto-approve "$@" > helper.log 2>&1 &
echo $! > "$PID_FILE"
echo "started: PID $(cat "$PID_FILE") (log: helper.log)"
