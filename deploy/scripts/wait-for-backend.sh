#!/usr/bin/env bash
# Wartet, bis die Platzbuchung unter TENNIS_VIS_URL erreichbar ist.
set -euo pipefail

URL="${TENNIS_VIS_URL:-http://127.0.0.1:8000}"
MAX_WAIT="${TENNIS_VIS_WAIT_SECONDS:-120}"

for ((i = 1; i <= MAX_WAIT; i++)); do
  if curl -fsS --max-time 2 "${URL}/" >/dev/null 2>&1; then
    exit 0
  fi
  sleep 1
done

echo "Platzbuchung nicht erreichbar: ${URL}" >&2
exit 1
