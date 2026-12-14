#!/usr/bin/env bash
# Lab 25 - disaster recovery drill: backup, destroy, restore, verify, kill a worker.
set -u
cd "$(dirname "$0")/.." || exit 1
OUT=evidence/labs_docker/m25_drill_report.md
D() { sg docker -c "$*"; }
mkdir -p backup

echo "# Lab 25 - disaster recovery drill ($(date -Is))" > "$OUT"
echo >> "$OUT"

# ---------- 1. backup
echo "## 1. Backup of /config" >> "$OUT"
TAR="backup/config-$(date +%F_%H%M).tgz"
tar czf "$TAR" docker-config
echo '```' >> "$OUT"
echo "backup file: $TAR  ($(du -h "$TAR" | cut -f1))" >> "$OUT"
tar tzf "$TAR" | head -5 >> "$OUT"
echo '```' >> "$OUT"
EV_BEFORE=$(python3 -c "
import sqlite3;c=sqlite3.connect('file:docker-config/frigate.db?mode=ro',uri=True)
print(c.execute('select count(*) from event').fetchone()[0])")
USERS=$(python3 -c "
import sqlite3;c=sqlite3.connect('file:docker-config/frigate.db?mode=ro',uri=True)
print(c.execute('select username||\":\"||role from user').fetchall())")
echo "events before: $EV_BEFORE, users: $USERS" >> "$OUT"

# ---------- 2. destroy
echo >> "$OUT"
echo "## 2. Destroy (compose down, config moved away)" >> "$OUT"
D "docker compose down" >> "$OUT" 2>&1
mv docker-config docker-config.broken
echo "docker-config renamed to docker-config.broken" >> "$OUT"
echo "config dir exists after destroy: $([ -d docker-config ] && echo yes || echo no)" >> "$OUT"

# ---------- 3. restore
echo >> "$OUT"
echo "## 3. Restore and start" >> "$OUT"
T0=$(date +%s)
tar xzf "$TAR" -C .
echo "restored from $TAR" >> "$OUT"
D "cd $PWD && docker compose up -d" >> "$OUT" 2>&1
for i in $(seq 1 120); do
  if curl -sf http://127.0.0.1:5000/api/version > /dev/null 2>&1; then break; fi
  sleep 1
done
T1=$(date +%s)
echo "recovery time to API ready: $((T1-T0)) s" >> "$OUT"

# ---------- 4. verify
echo >> "$OUT"
echo "## 4. Verify" >> "$OUT"
sleep 30
{
  echo "- version: $(curl -s http://127.0.0.1:5000/api/version)"
  echo "- events after restore: $(curl -s 'http://localhost:5000/api/events?limit=1' | head -c 80)..."
  echo "- event count in DB: $(python3 -c "
import sqlite3;c=sqlite3.connect('file:docker-config/frigate.db?mode=ro',uri=True)
print(c.execute('select count(*) from event').fetchone()[0])") (before: $EV_BEFORE)"
  echo "- users: $(python3 -c "
import sqlite3;c=sqlite3.connect('file:docker-config/frigate.db?mode=ro',uri=True)
print(c.execute('select username,role from user').fetchall())")"
  echo "- cameras: $(curl -s http://localhost:5000/api/stats | python3 -c "import json,sys;d=json.load(sys.stdin);print({k:v['camera_fps'] for k,v in d['cameras'].items()})")"
  echo "- TLS 8971: $(curl -sk -o /dev/null -w '%{http_code}' https://localhost:8971/api/version) without cookie"
  echo "- login: $(curl -sk -o /dev/null -w '%{http_code}' -X POST https://localhost:8971/api/login -H 'Content-Type: application/json' -d '{"user":"admin","password":"cc394fb34da99c2457053e820b52c938"}')"
} >> "$OUT"

# ---------- 5. kill a worker
echo >> "$OUT"
echo "## 5. Kill -9 the detector process, watchdog recovery" >> "$OUT"
PID=$(curl -s http://localhost:5000/api/stats | python3 -c "import json,sys;print(json.load(sys.stdin)['detectors']['cpu']['pid'])")
echo "detector pid before kill: $PID" >> "$OUT"
D "docker exec frigate kill -9 $PID" >> "$OUT" 2>&1
sleep 25
NEW=$(curl -s http://localhost:5000/api/stats | python3 -c "import json,sys;print(json.load(sys.stdin)['detectors']['cpu']['pid'])")
echo "detector pid after watchdog restart: $NEW" >> "$OUT"
echo "pid changed: $([ "$PID" != "$NEW" ] && echo yes || echo no)" >> "$OUT"
D "docker logs frigate --since 40s" 2>&1 | grep -iE "detector|watchdog|restart" | tail -6 >> "$OUT"
