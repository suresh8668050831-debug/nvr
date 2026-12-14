#!/usr/bin/env bash
# Stop the VisionGuard Docker lab.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
RUN=$ROOT/bin/run

D() { sg docker -c "$*"; }

D "cd $ROOT && docker compose down"

for name in cam_sub cam_hq mediamtx; do
  if [ -f "$RUN/$name.pid" ]; then
    kill "$(cat "$RUN/$name.pid")" 2>/dev/null
    rm -f "$RUN/$name.pid"
  fi
done
sleep 1
ss -ltn 2>/dev/null | grep -E ':(1883|5000|8554|8654|8971)' || echo "lab ports closed"
