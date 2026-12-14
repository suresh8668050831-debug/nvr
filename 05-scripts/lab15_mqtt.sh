#!/usr/bin/env bash
# Lab 15 - MQTT drill: capture events + availability, stop the broker, restart it.
set -u
cd "$(dirname "$0")/.." || exit 1
SUB=./bin/mqtt/bin/mosquitto_sub
OUT=evidence/labs_docker/m15_mqtt_drill.txt
D() { sg docker -c "$*"; }

: > "$OUT"
echo "### Lab 15 MQTT drill $(date -Is)" >> "$OUT"
echo >> "$OUT"

# 1. retained availability before the drill
echo "## 1. retained frigate/available before drill" >> "$OUT"
$SUB -h 127.0.0.1 -t 'frigate/available' -C 1 -W 5 -v >> "$OUT" 2>&1
echo >> "$OUT"

# 2. capture events for 40 s
echo "## 2. 40 s capture of frigate/events and availability" >> "$OUT"
timeout 40 $SUB -h 127.0.0.1 -t 'frigate/events' -t 'frigate/available' \
  -t 'frigate/warehouse_cam/motion/state' -v > /tmp/m15_capture.txt 2>&1
echo "captured lines: $(wc -l < /tmp/m15_capture.txt)" >> "$OUT"
echo "event publishes: $(grep -c '^frigate/events ' /tmp/m15_capture.txt)" >> "$OUT"
head -6 /tmp/m15_capture.txt >> "$OUT"
echo >> "$OUT"

# 3. stop the broker, watch Frigate complain
echo "## 3. broker stopped (docker stop mosquitto)" >> "$OUT"
D "docker stop mosquitto" >> "$OUT" 2>&1
sleep 30
D "docker logs frigate --since 45s" 2>&1 | grep -iE "mqtt|broker|disconnect|connect" | tail -5 >> "$OUT"
echo >> "$OUT"

# 4. bring it back
echo "## 4. broker started again (docker start mosquitto)" >> "$OUT"
D "docker start mosquitto" >> "$OUT" 2>&1
sleep 30
D "docker logs frigate --since 60s" 2>&1 | grep -iE "mqtt|broker" | tail -5 >> "$OUT"
echo >> "$OUT"

# 5. availability after recovery
echo "## 5. retained frigate/available after recovery" >> "$OUT"
$SUB -h 127.0.0.1 -t 'frigate/available' -C 1 -W 5 -v >> "$OUT" 2>&1
echo >> "$OUT"

# 6. new events still flow, and no backfill of missed ones
echo "## 6. 20 s capture after recovery" >> "$OUT"
timeout 20 $SUB -h 127.0.0.1 -t 'frigate/events' -v > /tmp/m15_after.txt 2>&1
echo "event publishes after recovery: $(grep -c '^frigate/events ' /tmp/m15_after.txt)" >> "$OUT"
grep '^frigate/events ' /tmp/m15_after.txt | head -2 | cut -c1-160 >> "$OUT"
