#!/usr/bin/env python3
"""Lab 14 - API verification suite against the live Frigate stack.

Checks every read endpoint that this host can exercise, plus the auth chain on
the TLS port and a set of negative cases. Writes:
  evidence/labs_docker/m14_api_suite.txt
  evidence/labs_docker/m14_api_suite.json
"""

import http.client
import json
import ssl
import time
import urllib.parse

HOST = "127.0.0.1"
PORT = 5000
TLS_PORT = 8971
OUT = "evidence/labs_docker"
PW = ""
for line in open("backup/admin-password.txt"):
    if line.startswith("password:"):
        PW = line.split(":", 1)[1].strip()

results = []


def req(method, path, port=PORT, body=None, headers=None, read=65536, tls=False):
    headers = dict(headers or {})
    ctx = ssl._create_unverified_context() if tls else None
    conn = (
        http.client.HTTPSConnection(HOST, port, timeout=20, context=ctx)
        if tls
        else http.client.HTTPConnection(HOST, port, timeout=20)
    )
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers.setdefault("Content-Type", "application/json")
    t0 = time.perf_counter()
    try:
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        raw = resp.read(read)
        ms = (time.perf_counter() - t0) * 1000
        return resp.status, dict(resp.getheaders()), raw, ms
    except Exception as exc:  # noqa: BLE001 - the suite records transport errors
        ms = (time.perf_counter() - t0) * 1000
        return "ERR", {}, str(exc).encode(), ms
    finally:
        conn.close()


def case(lab, name, method, path, expected, **kw):
    status, headers, body, ms = req(method, path, **kw)
    ok = status in expected if not isinstance(expected, str) else status == expected
    results.append({
        "name": name, "method": method, "path": path,
        "status": status, "expected": expected, "pass": bool(ok),
        "ms": round(ms, 1), "bytes": len(body),
        "ctype": headers.get("Content-Type", ""),
        "body_head": body[:180].decode("utf-8", "replace").replace("\n", " "),
    })
    print(f"[{'PASS' if ok else 'FAIL'}] {method:6s} {path:55s} {status} "
          f"({ms:.0f} ms, {len(body)} B) expected {expected}")
    return status, headers, body


# Pick live ids first.
_, _, raw, _ = req("GET", "/api/events?limit=1")
EID = json.loads(raw)[0]["id"] if json.loads(raw) else "none"
_, _, raw, _ = req("GET", "/api/review?limit=1")
RID = json.loads(raw)[0]["id"] if json.loads(raw) else "none"
NOW = int(time.time())

print(f"live event id: {EID}")
print(f"live review id: {RID}")
print("== core / status ==")
case("14", "version", "GET", "/api/version", [200])
case("14", "config", "GET", "/api/config", [200])
case("14", "config raw", "GET", "/api/config/raw", [200])
case("14", "config raw paths", "GET", "/api/config/raw_paths", [200])
case("14", "config schema", "GET", "/api/config/schema.json", [200])
case("14", "stats", "GET", "/api/stats", [200])
case("14", "stats history", "GET", "/api/stats/history", [200])
case("14", "auth headers (no cookie)", "GET", "/api/auth", [401])

print("== events and review ==")
case("14", "events default", "GET", "/api/events?limit=5", [200])
case("14", "events by camera", "GET", "/api/events?limit=3&camera=warehouse_cam", [200])
case("14", "events summary", "GET", "/api/events/summary?timezone=UTC", [200])
case("14", "events explore", "GET", "/api/events/explore?limit=3", [200, 422])
case("14", "events search (semantic search off)", "GET",
     "/api/events/search?query=person&limit=3", [400])
case("14", "event detail", "GET", f"/api/events/{EID}", [200])
case("14", "event snapshot", "GET", f"/api/events/{EID}/snapshot.jpg", [200])
case("14", "event thumbnail", "GET", f"/api/events/{EID}/thumbnail.jpg", [200])
case("14", "event snapshot clean", "GET", f"/api/events/{EID}/snapshot-clean.webp", [200])
case("14", "event preview gif", "GET", f"/api/events/{EID}/preview.gif", [200])
case("14", "event clip (first 64 KB)", "GET", f"/api/events/{EID}/clip.mp4", [200, 206],
     headers={"Range": "bytes=0-65535"})
case("14", "review list", "GET", "/api/review?limit=5", [200])
case("14", "review summary", "GET", "/api/review/summary", [200])
case("14", "review motion activity", "GET", "/api/review/activity/motion", [200])
case("14", "review by event", "GET", f"/api/review/event/{EID}", [200, 404])
case("14", "review segment", "GET", f"/api/review/{RID}", [200])
case("14", "review clip (first 64 KB)", "GET", f"/api/review/{RID}/clip.mp4", [200, 206],
     headers={"Range": "bytes=0-65535"})

print("== labels and metadata ==")
for p in ["/api/labels", "/api/audio_labels", "/api/sub_labels",
          "/api/categorized_object_names", "/api/profile", "/api/profile/active",
          "/api/profiles", "/api/ffmpeg/presets"]:
    case("14", p.rsplit("/", 1)[-1], "GET", p, [200])

print("== recordings and media ==")
for p in ["/api/recordings/summary", "/api/recordings/storage",
          f"/api/recordings/unavailable?cameras=warehouse_cam&after={NOW - 3600}&before={NOW}&scale=1",
          "/api/warehouse_cam", "/api/warehouse_cam/latest.jpg", "/api/warehouse_cam/grid.jpg",
          "/api/warehouse_cam/recordings", "/api/warehouse_cam/recordings/summary",
          f"/api/warehouse_cam/recordings/coverage?after={NOW - 3600}&before={NOW}",
          "/api/warehouse_cam/person/best.jpg",
          "/api/warehouse_cam/person/snapshot.jpg", "/api/warehouse_cam/person/thumbnail.jpg"]:
    case("14", p.replace("/api/", "").split("?")[0], "GET", p, [200])
case("14", "ptz info (no ptz configured)", "GET", "/api/warehouse_cam/ptz/info", [200, 400, 404])

print("== go2rtc, hardware, ops ==")
for p, exp in [
    ("/api/go2rtc/streams", [200]),
    # Embedded go2rtc has no configured streams (cameras use direct ffmpeg inputs).
    ("/api/go2rtc/streams/warehouse_cam", [500]),
    ("/api/go2rtc/streams/warehouse_cam/bitrate", [404]),
    ("/api/hardware/hwaccel", [200]),
    ("/api/hardware/probe", [200, 500]),
    ("/api/vainfo", [200, 400, 500]),
    ("/api/nvinfo", [200, 400, 500]),
    ("/api/metrics", [200, 403]),
    ("/api/timeline", [200]),
    ("/api/timeline/hourly", [200]),
    ("/api/triggers/status/warehouse_cam", [404]),
    ("/api/exports", [200]),
    ("/api/jobs/export", [200]),
    ("/api/notices", [200]),
    ("/api/notices/stats", [200]),
    ("/api/notices/muted_checks", [200]),
    # Webpush is not enabled in this config.
    ("/api/notifications/pubkey", [400]),
    ("/api/logs/frigate", [200]),
]:
    case("14", p.replace("/api/", ""), "GET", p, exp)

print("== negative cases ==")
case("14", "unknown endpoint", "GET", "/api/nope", [404])
case("14", "bad event id", "GET", "/api/events/not-an-id", [404])
case("14", "bad review id", "GET", "/api/review/not-an-id", [404])
case("14", "bad limit type", "GET", "/api/events?limit=abc", [422])
case("14", "bad label", "GET", "/api/warehouse_cam/unicorn/best.jpg", [404])
case("14", "unknown camera", "GET", "/api/nope_cam/latest.jpg", [404])
case("14", "bad image extension", "GET", "/api/warehouse_cam/latest.bmp", [400, 404, 422])
case("14", "wrong method on version", "DELETE", "/api/version", [405])
case("14", "wrong method on events", "PUT", "/api/events", [405])
case("14", "export without camera", "GET", "/api/export", [404])
case("14", "login endpoint on GET", "GET", "/api/login", [401])

print("== TLS 8971 auth chain ==")
case("14", "TLS version without cookie", "GET", "/api/version", [401], port=TLS_PORT, tls=True)
case("14", "TLS stats without cookie", "GET", "/api/stats", [401], port=TLS_PORT, tls=True)
status, headers, body = case("14", "TLS login", "POST", "/api/login", [200],
                             port=TLS_PORT, tls=True,
                             body={"user": "admin", "password": PW})
cookie = ""
for k, v in headers.items():
    if k.lower() == "set-cookie":
        cookie = v.split(";")[0]
if cookie:
    status, _, _, _ = req("GET", "/api/profile", port=TLS_PORT, tls=True,
                        headers={"Cookie": cookie})
    ok = status == 200
    results.append({"name": "TLS profile with cookie", "method": "GET",
                    "path": "/api/profile", "status": status, "expected": 200,
                    "pass": ok, "ms": 0, "bytes": 0, "ctype": "",
                    "body_head": "cookie from login"})
    print(f"[{'PASS' if ok else 'FAIL'}] GET    /api/profile (TLS, cookie) "
          f"{status} expected 200")

total = len(results)
passed = sum(1 for r in results if r["pass"])
by_status = {}
for r in results:
    key = str(r["status"])
    by_status[key] = by_status.get(key, 0) + 1

with open(f"{OUT}/m14_api_suite.json", "w") as fh:
    json.dump(results, fh, indent=2)

lines = [
    "# Lab 14 - API verification suite (live stack)",
    f"Date: {time.strftime('%Y-%m-%dT%H:%M:%S%z')}",
    "Frigate 0.19.0-5cbfe3be on 127.0.0.1:5000 (internal), 8971 (TLS + auth)",
    "",
    f"Cases: {total}   Pass: {passed}   Fail: {total - passed}",
    f"HTTP status distribution: {json.dumps(by_status, sort_keys=True)}",
    "",
    "## Results",
    "",
    "| # | Check | Method | Path | Expected | Status | Latency ms | Result |",
    "|---|-------|--------|------|----------|--------|------------|--------|",
]
for i, r in enumerate(results, 1):
    lines.append(f"| {i} | {r['name']} | {r['method']} | `{r['path']}` | "
                 f"{r['expected']} | {r['status']} | {r['ms']:.0f} | "
                 f"{'PASS' if r['pass'] else 'FAIL'} |")
lines += ["", "## Response samples", ""]
for r in results:
    if r["name"] in ("version", "export without camera", "bad limit type",
                     "bad event id", "TLS version without cookie"):
        lines.append(f"`{r['method']} {r['path']}` -> {r['status']}: {r['body_head']}")
        lines.append("")

with open(f"{OUT}/m14_api_suite.txt", "w") as fh:
    fh.write("\n".join(lines))

print(f"\n{passed}/{total} cases passed")
raise SystemExit(0 if passed == total else 1)
