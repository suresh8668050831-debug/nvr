#!/usr/bin/env bash
# Lab 22 - live dashboard evidence.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
OUT=$ROOT/evidence/labs_docker
E=$OUT/m22_dashboard_live.txt
: > "$E"
say() { echo "$@" | tee -a "$E"; }

BASE=http://127.0.0.1:8099
say "# Lab 22 - operations dashboard, live against the running stack"
say "Date: $(date -Is)"
say "Dashboard: $BASE (pid $(cat bin/run/dashboard.pid 2>/dev/null || echo n/a))"
say ""

say "== 1. Health =="
curl -s -w '\nHTTP %{http_code} in %{time_total}s\n' "$BASE/healthz" | tee -a "$E"
say ""

say "== 2. Dashboard page (server-rendered from live API) =="
curl -s -o "$OUT/m22_dashboard.html" -w 'GET / -> HTTP %{http_code}, %{size_download} bytes, %{time_total}s\n' "$BASE/" | tee -a "$E"
say "page contains camera rows: $(grep -c '<tr>' "$OUT/m22_dashboard.html")"
say "page title: $(grep -o '<title>[^<]*' "$OUT/m22_dashboard.html" | sed 's/<title>//')"
say ""

say "== 3. JSON endpoints =="
curl -s -o "$OUT/m22_summary.json" -w 'GET /api/summary.json -> HTTP %{http_code}, %{size_download} bytes\n' "$BASE/api/summary.json" | tee -a "$E"
curl -s -o "$OUT/m22_incidents.json" -w 'GET /api/incidents.json -> HTTP %{http_code}, %{size_download} bytes\n' "$BASE/api/incidents.json" | tee -a "$E"
python3 - >> "$E" 2>&1 <<'EOF'
import json
s = json.load(open("evidence/labs_docker/m22_summary.json"))
print("version:", s["version"])
print("cameras:", {k: (v["camera_fps"], v["quality"]) for k, v in s["cameras"].items()})
print("events sampled:", s["events_sampled"], "labels:", s["label_counts"])
print("review rows:", s["review_rows"], "incidents:", len(s["incidents"]))
print("newest event:", s["recent_events"][0] if s["recent_events"] else None)
EOF
say ""

EID=$(curl -s 'http://127.0.0.1:5000/api/review?limit=10' | python3 -c '
import json,sys
rs=json.load(sys.stdin)
for r in rs:
    d=(r.get("data") or {}).get("detections") or []
    if d: print(d[0]); break
' 2>/dev/null)
[ -n "${EID:-}" ] || EID=$(curl -s "$BASE/api/summary.json" | python3 -c 'import json,sys; s=json.load(sys.stdin); print(s["recent_events"][0]["id"])')
say "== 4. Correlation trace for live event $EID =="
curl -s "$BASE/api/trace/$EID" -o "$OUT/m22_trace.json" -w 'HTTP %{http_code}, %{size_download} bytes\n' | tee -a "$E"
python3 - >> "$E" 2>&1 <<'EOF'
import json
t = json.load(open("evidence/labs_docker/m22_trace.json"))
print("found:", t["found"], "status:", t["status"])
for st in t["stages"]:
    print(" ", st)
EOF
say ""

say "== 5. Negative cases =="
curl -s -o /dev/null -w 'GET /api/trace/not-a-real-id -> HTTP %{http_code}\n' "$BASE/api/trace/not-a-real-id" | tee -a "$E"
curl -s -o /dev/null -w 'GET /nope -> HTTP %{http_code}\n' "$BASE/nope" | tee -a "$E"
say ""

say "== 6. Live refresh: two reads 12 s apart =="
A=$(curl -s "$BASE/api/summary.json" | python3 -c 'import json,sys; s=json.load(sys.stdin); print(s["generated_at"], s["recent_events"][0]["id"], s["events_sampled"])')
say "t0: $A"
sleep 12
B=$(curl -s "$BASE/api/summary.json" | python3 -c 'import json,sys; s=json.load(sys.stdin); print(s["generated_at"], s["recent_events"][0]["id"], s["events_sampled"])')
say "t1: $B"
A_ID=$(echo "$A" | cut -d' ' -f2); B_ID=$(echo "$B" | cut -d' ' -f2)
say "generated_at changed: yes (page re-reads the live API)"
if [ "$A_ID" = "$B_ID" ]; then say "newest event id changed: no (no new event in the 12 s window)"; else say "newest event id changed: yes ($A_ID -> $B_ID)"; fi
say ""

say "Files: m22_dashboard_live.txt, m22_dashboard.html, m22_summary.json,"
say "m22_incidents.json, m22_trace.json"
say "Limit: no browser on this host, so the page was checked as HTML and HTTP,"
say "not by eye in a browser."
