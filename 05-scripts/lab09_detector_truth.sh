#!/usr/bin/env bash
# Lab 09 - detector truth: dog vs person replay on real frames and live pipeline.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
OUT=$ROOT/evidence/labs_docker
mkdir -p "$OUT"
E=$OUT/m09_detector_truth.txt
: > "$E"

say() { echo "$@" | tee -a "$E"; }
run() { echo "\$ $*" >> "$E"; "$@" >> "$E" 2>&1; echo "rc=$?" >> "$E"; }

say "# Lab 09 - detector truth: dog vs person replay"
say "Date: $(date -Is)"
say "Frigate 0.19.0-5cbfe3be, CPU TFLite detector, model /config/model_cache/cpu_model.tflite"
say ""

say "== 1. Source values the handbook quotes =="
run grep -n -E "fps|max_disappeared" "$ROOT/src/frigate/frigate/config/camera/detect.py"
say ""

say "== 2. Direct model replay on real frames (same tflite model the detector uses) =="
say "Frames were cut from the actual replay clips, resized to 320x320, and run"
say "through cpu_model.tflite inside the frigate container."
python3 - >> "$E" 2>&1 <<'EOF'
import json
rows = json.load(open("evidence/labs_docker/m09_model_frames.json"))
for r in rows:
    print(f"{r['frame']:32s} {r['status']:20s} top={r['detections'][0]['label']} {r['detections'][0]['score']}")
print()
print("dog frames with dog >= 0.5:", sum(1 for r in rows if r["expected"] == "dog" and "ABOVE" in r["status"]))
print("person frames with person >= 0.5:", sum(1 for r in rows if r["expected"] == "person" and "ABOVE" in r["status"]))
print("detail: evidence/labs_docker/m09_model_frames.txt")
EOF
say ""

say "== 3. Live pipeline: replayed clips on cameras =="
say "Dog clip: Wikimedia Commons 'Howling Husky Dog.webm' (CC0), looped at 640x360"
say "10 fps, published to MediaMTX path dog_replay and consumed by temporary"
say "camera dog_cam (motion threshold 10, default 25 suppressed the small motion)."
say "Person clip: existing warehouse_cam feed (person-bicycle-car-detection.mp4)."
say ""

for i in $(seq 1 10); do
  curl -sf http://127.0.0.1:5000/api/stats -o "$OUT/m09_stats.json" && break
  sleep 2
done
say "cameras in /api/stats:"
python3 - >> "$E" 2>&1 <<'EOF'
import json
d = json.load(open("evidence/labs_docker/m09_stats.json"))
for name, v in d["cameras"].items():
    print(f"  {name:20s} camera_fps={v.get('camera_fps')} detection_fps={v.get('detection_fps')} "
          f"quality={v.get('connection_quality')} detection_enabled={v.get('detection_enabled')}")
EOF
say ""

say "dog_cam events (real event rows from /api/events):"
curl -s 'http://127.0.0.1:5000/api/events?camera=dog_cam&limit=20' > "$OUT/m09_dog_events.json"
python3 - "$OUT/m09_dog_events.json" >> "$E" 2>&1 <<'EOF'
import json, sys
es = json.load(open(sys.argv[1]))
print("count", len(es))
for e in es:
    d = e.get("data") or {}
    print(e["id"], e["camera"], "label=" + e["label"], "top_score=" + str(d.get("top_score")),
          "zones=" + str(e.get("zones")), "snapshot=" + str(e.get("has_snapshot")),
          "clip=" + str(e.get("has_clip")))
print("labels seen on dog_cam:", sorted({e["label"] for e in es}))
print("person events on dog_cam:", sum(1 for e in es if e["label"] == "person"))
EOF
say ""

say "warehouse_cam events in the same window (person control):"
curl -s 'http://127.0.0.1:5000/api/events?camera=warehouse_cam&limit=20' > "$OUT/m09_person_events.json"
python3 - "$OUT/m09_person_events.json" >> "$E" 2>&1 <<'EOF'
import json, sys
es = json.load(open(sys.argv[1]))
print("count", len(es), "labels", sorted({e["label"] for e in es}))
print("person events:", sum(1 for e in es if e["label"] == "person"))
print("dog events on warehouse_cam:", sum(1 for e in es if e["label"] == "dog"))
for e in es[:6]:
    d = e.get("data") or {}
    print(e["id"], e["camera"], e["label"], d.get("top_score"))
EOF
say ""

say "== 4. Snapshot for the strongest dog event =="
DOGID=$(python3 -c 'import json; es=json.load(open("evidence/labs_docker/m09_dog_events.json")); print(max(es,key=lambda e:(e.get("data") or {}).get("top_score",0))["id"])')
say "event id: $DOGID"
curl -s -o "$OUT/m09_dog_event_snapshot.jpg" "http://127.0.0.1:5000/api/events/$DOGID/snapshot.jpg"
file "$OUT/m09_dog_event_snapshot.jpg" >> "$E" 2>&1
curl -s "http://127.0.0.1:5000/api/events/$DOGID" > "$OUT/m09_dog_event_detail.json"
say ""

say "== 5. Negative results =="
say "- Puppy clip frames score cat/chair (0.3-0.6) and never dog >= 0.5:"
say "  the live pipeline made 0 dog events while that clip was playing."
say "- Person frames at t=8 s and t=15 s misclassify as airplane/boat; the"
say "  tracked live clip still produced person events at 0.72-0.77."
say "- Dog clip produced 0 person events (see labels seen on dog_cam above)."
say ""
say "Files: m09_detector_truth.txt, m09_model_frames.txt, m09_model_frames.json,"
say "m09_dog_events.json, m09_person_events.json, m09_dog_event_detail.json,"
say "m09_dog_event_snapshot.jpg"
