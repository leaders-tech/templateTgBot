#!/bin/sh
# This file stops a local process that listens on one TCP port.
# Edit this file only when agent/local process cleanup changes.
# Copy this pattern when adding another small local cleanup helper.
set -eu

PORT="${1:-}"

if [ -z "$PORT" ]; then
  echo "Usage: scripts/kill_port.sh PORT" >&2
  exit 1
fi

PIDS="$(lsof -ti tcp:"$PORT" 2>/dev/null || true)"

if [ -n "$PIDS" ]; then
  kill $PIDS 2>/dev/null || true
fi
