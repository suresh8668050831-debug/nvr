#!/usr/bin/env bash
# Start the VisionGuard Docker lab: synthetic RTSP cameras + mqtt + frigate.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
LOG=$ROOT/logs
RUN=$ROOT/bin/run
mkdir -p "$LOG" "$RUN"

# Docker group is not in this shell's group set; go through sg.
D() { sg docker -c "$*"; }

alive() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }

# 1. synthetic RTSP cameras (MediaMTX on 8654, avoids frigate's 8554)
if ! alive "$RUN/mediamtx.pid"; then
  # MediaMTX 1.22 reads these settings from env vars, not flags.
  MTX_RTSPADDRESS=:8654 MTX_RTMPADDRESS=:1935 MTX_HLSADDRESS=:8888 \
    MTX_WEBRTCADDRESS=:8889 MTX_API=no \
    setsid nohup "$ROOT/bin/mediamtx/mediamtx" "$ROOT/bin/mediamtx/mediamtx.yml" \
    > "$LOG/mediamtx.log" 2>&1 &
  echo $! > "$RUN/mediamtx.pid"
  echo "mediamtx started"
  sleep 3
fi

if ! alive "$RUN/cam_sub.pid"; then
  setsid nohup "$ROOT/bin/ffmpeg7/bin/ffmpeg" -hide_banner -loglevel warning -re -stream_loop -1 \
    -i "$ROOT/media/person-bicycle-car-detection.mp4" \
    -vf scale=640:360 -c:v libx264 -preset veryfast -tune zerolatency -g 25 -an \
    -f rtsp rtsp://127.0.0.1:8654/warehouse_cam_sub \
    > "$LOG/cam_sub.log" 2>&1 &
  echo $! > "$RUN/cam_sub.pid"
  echo "sub camera publisher started"
fi

if ! alive "$RUN/cam_hq.pid"; then
  setsid nohup "$ROOT/bin/ffmpeg7/bin/ffmpeg" -hide_banner -loglevel warning -re -stream_loop -1 \
    -i "$ROOT/media/person-bicycle-car-detection.mp4" \
    -vf scale=1280:720 -c:v libx264 -preset veryfast -g 50 -an \
    -f rtsp rtsp://127.0.0.1:8654/warehouse_cam_hq \
    > "$LOG/cam_hq.log" 2>&1 &
  echo $! > "$RUN/cam_hq.pid"
  echo "hq camera publisher started"
fi

sleep 4

# 2. containers
D "cd $ROOT && docker compose up -d" || exit 1

# 3. wait for the API
for i in $(seq 1 60); do
  if curl -sf http://127.0.0.1:5000/api/version > /dev/null 2>&1; then
    echo "frigate ready: $(curl -s http://127.0.0.1:5000/api/version)"
    exit 0
  fi
  sleep 2
done
echo "frigate did not answer on 5000; see docker logs frigate"
exit 1
