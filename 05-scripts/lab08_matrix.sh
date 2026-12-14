#!/usr/bin/env bash
# Lab 08 - motion experiment matrix, part A: threshold sensitivity.
set -u
cd "$(dirname "$0")/.." || exit 1
SUB=./bin/mqtt/bin/mosquitto_sub
PUB=./bin/mqtt/bin/mosquitto_pub
OUT=evidence/labs_docker/m08_motion_matrix.md
MEASURE=./bin/measure_motion.py

st() { $SUB -h 127.0.0.1 -t "frigate/warehouse_cam/motion_threshold/state" -C 1 -W 3 2>/dev/null; }
set_th() { $PUB -h 127.0.0.1 -t "frigate/warehouse_cam/motion_threshold/set" -m "$1"; sleep 2; }
det_fps() { curl -s http://localhost:5000/api/stats | python3 -c "import json,sys;d=json.load(sys.stdin);print('detect_fps',d['cameras']['warehouse_cam']['detection_fps'],'inference_ms',d['detectors']['cpu']['inference_speed'])"; }

{
  echo "# Lab 08 - motion experiment matrix ($(date -Is))"
  echo
  echo "Camera: warehouse_cam, sub stream 640x360, detect 5 fps, CPU detector."
  echo "Metric A: motion boxes per 10 s segment (Recordings.motion)."
  echo "Metric B: motion area per segment (sum of the 16x16 motion heatmap) - the honest sensitivity signal."
  echo "Source: frigate/motion/improved_motion.py; motion.threshold = pixel difference, higher = less sensitive."
  echo
  echo "## Experiment 1 - baseline, motion.threshold = 25"
  echo '```'
  echo "state topic: $(st)"
  det_fps
  python3 "$MEASURE" warehouse_cam 120
  echo '```'
} > "$OUT"

for th in 3 30; do
  set_th "$th"
  sleep 120
  {
    echo
    echo "## Experiment 1b - motion.threshold = $th (sent at runtime over MQTT)"
    echo '```'
    echo "state topic: $(st)"
    det_fps
    python3 "$MEASURE" warehouse_cam 120
    echo '```'
  } >> "$OUT"
done

set_th 25
echo >> "$OUT"
echo "Restored motion.threshold = 25 (state topic: $(st))." >> "$OUT"
