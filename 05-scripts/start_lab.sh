#!/bin/bash
# Start the native VisionGuard lab stack: MQTT broker, Frigate, and the
# nginx stand-in on port 5000.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/venv/bin/python"
LOG="$ROOT/logs"
mkdir -p "$LOG" /tmp/cache "$ROOT/frigate-media"/{clips,recordings,exports}

start() {  # name, command...
    local name="$1"; shift
    if pgrep -f "$name" >/dev/null; then
        echo "$name already running"
        return 0
    fi
    setsid "$@" >> "$LOG/$name.log" 2>&1 < /dev/null &
    disown
    echo "started $name (pid $!)"
}

start "mosquitto" "$ROOT/bin/mqtt/bin/mosquitto" -c "$ROOT/bin/mqtt/mosquitto.conf"
sleep 1

export PYTHONPATH="$ROOT/src/frigate"
export FRIGATE_CONFIG_DIR="$ROOT/frigate-config"
export FRIGATE_BASE_DIR="$ROOT/frigate-media"
export FRIGATE_CACHE_DIR=/tmp/cache
export FRIGATE_SQLITE_VEC_PATH="$ROOT/venv/lib/python3.12/site-packages/sqlite_vec/vec0"
cd "$ROOT/src/frigate" || exit 1
start "frigate-native" "$PY" -m frigate

sleep 8
cd "$ROOT" || exit 1
start "nginx_stub" "$PY" "$ROOT/bin/nginx_stub.py"

for i in $(seq 1 60); do
    if curl -fsS -m 2 http://127.0.0.1:5000/api/version >/dev/null 2>&1; then
        echo "ready: http://127.0.0.1:5000/api/version -> $(curl -fsS http://127.0.0.1:5000/api/version)"
        exit 0
    fi
    sleep 2
done
echo "not ready; see $LOG/frigate-native.log"
exit 1
