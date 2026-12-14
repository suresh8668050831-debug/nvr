#!/usr/bin/env bash
# Start/stop the Lab 22 live dashboard (pidfile based, no root).
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
RUN=$ROOT/bin/run
LOG=$ROOT/logs
PIDFILE=$RUN/dashboard.pid
alive() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }

case "${1:-start}" in
  start)
    if alive "$PIDFILE"; then echo "dashboard already running (pid $(cat "$PIDFILE"))"; exit 0; fi
    mkdir -p "$RUN" "$LOG"
    setsid nohup python3 "$ROOT/bin/dashboard_live.py" > "$LOG/dashboard.log" 2>&1 &
    echo $! > "$PIDFILE"
    for i in $(seq 1 20); do
      if curl -sf http://127.0.0.1:8099/healthz >/dev/null 2>&1; then
        echo "dashboard started (pid $(cat "$PIDFILE")) on http://127.0.0.1:8099"
        exit 0
      fi
      sleep 0.5
    done
    echo "dashboard did not answer; see $LOG/dashboard.log"; exit 1
    ;;
  stop)
    if alive "$PIDFILE"; then kill "$(cat "$PIDFILE")"; echo "dashboard stopped"; else echo "dashboard not running"; fi
    rm -f "$PIDFILE"
    ;;
  status)
    if alive "$PIDFILE"; then echo "dashboard running (pid $(cat "$PIDFILE"))"; else echo "dashboard stopped"; exit 1; fi
    ;;
  *) echo "usage: $0 {start|stop|status}"; exit 2 ;;
esac
