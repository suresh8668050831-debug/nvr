#!/usr/bin/env bash
# Start/stop the Lab 07 go2rtc restream service (no root, pidfile based).
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
RUN=$ROOT/bin/run
LOG=$ROOT/logs
PIDFILE=$RUN/go2rtc.pid

alive() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }

case "${1:-start}" in
  start)
    if alive "$PIDFILE"; then echo "go2rtc already running (pid $(cat "$PIDFILE"))"; exit 0; fi
    mkdir -p "$RUN" "$LOG"
    setsid nohup "$ROOT/bin/go2rtc/go2rtc" -config "$ROOT/bin/go2rtc/go2rtc-live.yaml" \
      > "$LOG/go2rtc.log" 2>&1 &
    echo $! > "$PIDFILE"
    for i in $(seq 1 20); do
      if curl -sf http://127.0.0.1:1984/api >/dev/null 2>&1; then
        echo "go2rtc started (pid $(cat "$PIDFILE")) api=http://127.0.0.1:1984 rtsp=rtsp://127.0.0.1:8556"
        exit 0
      fi
      sleep 0.5
    done
    echo "go2rtc did not answer; see $LOG/go2rtc.log"; exit 1
    ;;
  stop)
    if alive "$PIDFILE"; then kill "$(cat "$PIDFILE")"; echo "go2rtc stopped"; else echo "go2rtc not running"; fi
    rm -f "$PIDFILE"
    ;;
  status)
    if alive "$PIDFILE"; then echo "go2rtc running (pid $(cat "$PIDFILE"))"; else echo "go2rtc stopped"; exit 1; fi
    ;;
  *) echo "usage: $0 {start|stop|status}"; exit 2 ;;
esac
