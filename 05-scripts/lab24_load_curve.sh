#!/usr/bin/env bash
# Lab 24 - load curve: 1, 2, 3 detect cameras, then detect.fps 10.
set -u
cd "$(dirname "$0")/.." || exit 1
OUT=evidence/labs_docker/m24_load_curve.md
D() { sg docker -c "$*"; }
CFG=docker-config/config.yml
cp /tmp/config-lab24-base.yml "$CFG"

snap() {  # snap <label> <file>
  curl -s http://localhost:5000/api/stats > "evidence/labs_docker/$2"
  python3 - "$1" "$2" >> "$OUT" <<'PY'
import json, sys
label, f = sys.argv[1], sys.argv[2]
d = json.load(open(f"evidence/labs_docker/{f}"))
cams = {k: v for k, v in d["cameras"].items() if v.get("detection_enabled")}
det = sum(c["detection_fps"] for c in cams.values())
tot = d.get("cpu_usages", {}).get("frigate.full_system", {}).get("cpu", "?")
inf = d.get("detectors", {}).get("cpu", {}).get("inference_speed", 0)
print(f"| {label} | {len(cams)} | {det:.1f} | {(det/len(cams) if cams else 0):.1f} | {inf:.1f} | {tot} |")
PY
}

add_cameras() {  # add_cameras <n>  (always starts from the 2-camera base file)
  cp /tmp/config-lab24-base.yml docker-config/config.yml
  python3 - "$1" <<'PY'
import sys
n = int(sys.argv[1])
p = 'docker-config/config.yml'
s = open(p).read()
extra = ""
for i in range(2, n + 1):
    extra += f"""  warehouse_cam_{i}:
    ffmpeg:
      inputs:
        - path: rtsp://host.docker.internal:8654/warehouse_cam_sub
          roles:
            - detect
    detect:
      width: 640
      height: 360
      fps: 5
    record:
      enabled: false
    snapshots:
      enabled: false
"""
anchor = "version: 0.19-0"
s = s.replace(anchor, extra + anchor, 1)
open(p, 'w').write(s)
PY
}

echo "# Lab 24 - load curve measurement ($(date -Is))" > "$OUT"
echo >> "$OUT"
echo "CPU-only detector (ssdlite CPU model), synthetic RTSP sources on 8654." >> "$OUT"
echo "Each camera: 640x360 detect stream. Host CPU total comes from frigate.full_system." >> "$OUT"
echo >> "$OUT"
echo "| step | detect cameras | total detect fps | detect fps per camera | inference ms | CPU % |" >> "$OUT"
echo "|---|---|---|---|---|---|" >> "$OUT"

D "docker restart frigate" >/dev/null; sleep 55
snap "1 camera, detect.fps 5" m24_stats_c1.json

add_cameras 2
D "docker restart frigate" >/dev/null; sleep 60
snap "2 cameras, detect.fps 5" m24_stats_c2.json

add_cameras 3
D "docker restart frigate" >/dev/null; sleep 60
snap "3 cameras, detect.fps 5" m24_stats_c3.json

python3 - <<'PY'
p='docker-config/config.yml'
s=open(p).read()
s=s.replace("""    detect:
      width: 640
      height: 360
      fps: 5""","""    detect:
      width: 640
      height: 360
      fps: 10""")
open(p,'w').write(s)
PY
D "docker restart frigate" >/dev/null; sleep 60
snap "3 cameras, detect.fps 10" m24_stats_c3_fps10.json

echo >> "$OUT"
echo "Snapshots: m24_stats_c1.json, m24_stats_c2.json, m24_stats_c3.json, m24_stats_c3_fps10.json." >> "$OUT"
