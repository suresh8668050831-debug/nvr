#!/usr/bin/env bash
# Lab 07 - go2rtc restream as a service: live evidence.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
OUT=$ROOT/evidence/labs_docker
mkdir -p "$OUT"
E=$OUT/m07_go2rtc_service.txt
: > "$E"

say() { echo "$@" | tee -a "$E"; }
run() { echo "\$ $*" >> "$E"; "$@" >> "$E" 2>&1; echo "rc=$?" >> "$E"; }

say "# Lab 07 - go2rtc restream service (live)"
say "Date: $(date -Is)"
say "go2rtc version: $("$ROOT/bin/go2rtc/go2rtc" -version 2>&1 | head -1)"
say ""
say "== 1. Service is running (pidfile) =="
run "$ROOT/bin/go2rtc_service.sh" status
say ""

say "== 2. go2rtc API /api =="
run curl -s http://127.0.0.1:1984/api
say ""
say "== 3. Streams known to the service =="
run curl -s http://127.0.0.1:1984/api/streams
say ""

say "== 4. Probe the restreamed RTSP output (port 8556) =="
echo "\$ ffprobe rtsp://127.0.0.1:8556/warehouse_restream" >> "$E"
"$ROOT/bin/ffprobe" -v error -rtsp_transport tcp \
  -show_entries stream=codec_name,width,height,avg_frame_rate,bit_rate \
  -of default=nw=1 rtsp://127.0.0.1:8556/warehouse_restream >> "$E" 2>&1
echo "rc=$?" >> "$E"
say ""

say "== 5. Decode 100 frames from the restream =="
echo "\$ ffmpeg -i rtsp://127.0.0.1:8556/warehouse_restream -frames:v 100 -f null -" >> "$E"
"$ROOT/bin/ffmpeg7/bin/ffmpeg" -hide_banner -rtsp_transport tcp \
  -i rtsp://127.0.0.1:8556/warehouse_restream -frames:v 100 -f null - \
  > "$OUT/m07_go2rtc_decode.log" 2>&1
rc=$?
tail -3 "$OUT/m07_go2rtc_decode.log" >> "$E"
echo "rc=$rc" >> "$E"
say ""

say "== 6. Consumer visible while a client is attached =="
"$ROOT/bin/ffmpeg7/bin/ffmpeg" -hide_banner -loglevel error -rtsp_transport tcp \
  -i rtsp://127.0.0.1:8556/warehouse_restream -t 6 -f null - >/dev/null 2>&1 &
FF=$!
sleep 3
curl -s http://127.0.0.1:1984/api/streams >> "$E"
echo >> "$E"
wait $FF 2>/dev/null
say "(consumer list captured 3 s into a 6 s pull)"
say ""

say "== 7. Restart the service, restream comes back =="
run "$ROOT/bin/go2rtc_service.sh" stop
run "$ROOT/bin/go2rtc_service.sh" start
sleep 2
echo "\$ ffprobe rtsp://127.0.0.1:8556/warehouse_restream" >> "$E"
"$ROOT/bin/ffprobe" -v error -rtsp_transport tcp \
  -show_entries stream=codec_name,width,height -of csv=p=0 \
  rtsp://127.0.0.1:8556/warehouse_restream >> "$E" 2>&1
echo "rc=$?" >> "$E"
say ""

N=$OUT/m07_go2rtc_negative.txt
: > "$N"
say2() { echo "$@" | tee -a "$N"; }
say2 "# Lab 07 - go2rtc negative cases"
say2 "== NEG: unknown stream name =="
curl -s -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:1984/api/streams?src=no_such_stream >> "$N"
echo "\$ ffprobe rtsp://127.0.0.1:8556/no_such_stream" >> "$N"
"$ROOT/bin/ffprobe" -v error -rtsp_transport tcp \
  rtsp://127.0.0.1:8556/no_such_stream >> "$N" 2>&1
echo "rc=$?" >> "$N"
say2 "== NEG: upstream has no publisher =="
echo "\$ curl -s http://127.0.0.1:1984/api/streams?src=dog_replay" >> "$N"
curl -s 'http://127.0.0.1:1984/api/streams?src=dog_replay' >> "$N"
echo >> "$N"
say2 "== NEG: wrong port 8557 =="
"$ROOT/bin/ffprobe" -v error -rtsp_transport tcp rtsp://127.0.0.1:8557/warehouse_restream >> "$N" 2>&1
echo "rc=$?" >> "$N"

say ""
say "== Evidence files =="
say "m07_go2rtc_service.txt (this file), m07_go2rtc_decode.log, m07_go2rtc_negative.txt"
say "go2rtc log: logs/go2rtc.log"
