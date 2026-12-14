#!/usr/bin/env python3
"""Lab 22 - live operations dashboard for the VisionGuard stack.

Server-rendered HTML plus JSON endpoints, fed by the running Frigate API on
127.0.0.1:5000. No build step and no external packages.

  GET /                    dashboard page
  GET /healthz             liveness JSON
  GET /api/summary.json    camera health + counts
  GET /api/incidents.json  recent events grouped into incidents (Lab 19 rule)
  GET /api/trace/<id>      event -> review -> evidence path (Lab 22 rule)
"""

import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FRIGATE = os.environ.get("FRIGATE_API", "http://127.0.0.1:5000")
PORT = int(os.environ.get("DASHBOARD_PORT", "8099"))
ADJACENT = {("warehouse_cam", "warehouse_cam_hq"), ("warehouse_cam_hq", "warehouse_cam")}
INCIDENT_GAP = 15.0


def api(path, timeout=8):
    with urllib.request.urlopen(f"{FRIGATE}/api{path}", timeout=timeout) as r:
        return json.load(r)


def api_text(path):
    with urllib.request.urlopen(f"{FRIGATE}/api{path}", timeout=8) as r:
        return r.read().decode().strip()


def api_status(path):
    try:
        with urllib.request.urlopen(f"{FRIGATE}/api{path}", timeout=8) as r:
            return r.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:  # noqa: BLE001
        return 0


def events(limit=40):
    return api(f"/events?limit={limit}")


def reviews(limit=10):
    return api(f"/review?limit={limit}")


def incident_groups(evs):
    """Same rule as the Lab 19 prototype: one incident when label matches,
    cameras are adjacent, and start times are within 15 s."""
    groups = []
    for e in sorted(evs, key=lambda x: x["start_time"]):
        placed = False
        for g in groups:
            last = g[-1]
            same_label = e["label"] == last["label"]
            gap = e["start_time"] - last["start_time"]
            cameras = {x["camera"] for x in g}
            adjacent = e["camera"] in cameras or (last["camera"], e["camera"]) in ADJACENT
            if same_label and 0 <= gap <= INCIDENT_GAP and adjacent:
                g.append(e)
                placed = True
                break
        if not placed:
            groups.append([e])
    out = []
    for g in groups:
        out.append({
            "incident_id": f"inc-{int(g[0]['start_time'] * 1000)}",
            "label": g[0]["label"],
            "cameras": sorted({x["camera"] for x in g}),
            "event_ids": [x["id"] for x in g],
            "start": min(x["start_time"] for x in g),
            "end": max((x["end_time"] or x["start_time"]) for x in g),
            "top_score": max((x.get("data") or {}).get("top_score") or 0 for x in g),
            "zones": sorted({z for x in g for z in (x.get("zones") or [])}),
        })
    return sorted(out, key=lambda x: -x["start"])


def trace(correlation_id):
    """Resolve event -> review -> evidence for the dashboard trace panel."""
    stages = []
    status = 0
    try:
        ev = api(f"/events/{correlation_id}")
        status = 200
        stages.append({"stage": "event", "status": "found", "camera": ev.get("camera"),
                       "label": ev.get("label"),
                       "score": (ev.get("data") or {}).get("top_score"),
                       "time": ev.get("start_time")})
    except Exception:  # noqa: BLE001
        return {"correlation_id": correlation_id, "found": False, "status": 404, "stages": []}

    try:
        rev = reviews(50)
        match = None
        for r in rev:
            dets = (r.get("data") or {}).get("detections") or []
            if correlation_id in dets:
                match = r
                break
        if match:
            stages.append({"stage": "review", "status": "linked",
                           "review_id": match["id"], "severity": match.get("severity"),
                           "reviewed": match.get("has_been_reviewed")})
        else:
            stages.append({"stage": "review", "status": "no review row in last 50"})
    except Exception as exc:  # noqa: BLE001
        stages.append({"stage": "review", "status": f"error: {exc}"})

    snap = api_status(f"/events/{correlation_id}/snapshot.jpg")
    thumb = api_status(f"/events/{correlation_id}/thumbnail.jpg")
    clip = api_status(f"/events/{correlation_id}/clip.mp4")
    stages.append({"stage": "evidence", "snapshot_http": snap,
                   "thumbnail_http": thumb, "clip_http": clip})
    return {"correlation_id": correlation_id, "found": True,
            "status": status, "stages": stages}


def summary():
    st = api("/stats")
    evs = events(40)
    rev = reviews(10)
    cams = {}
    for name, v in st.get("cameras", {}).items():
        cams[name] = {
            "camera_fps": v.get("camera_fps"),
            "detection_fps": v.get("detection_fps"),
            "quality": v.get("connection_quality"),
            "reconnects_last_hour": v.get("reconnects_last_hour"),
            "detect_enabled": v.get("detection_enabled"),
        }
    counts = defaultdict(int)
    for e in evs:
        counts[e["label"]] += 1
    return {
        "generated_at": time.time(),
        "version": api_text("/version"),
        "cameras": cams,
        "events_sampled": len(evs),
        "label_counts": dict(counts),
        "review_rows": len(rev),
        "incidents": incident_groups(evs),
        "recent_events": [
            {"id": e["id"], "camera": e["camera"], "label": e["label"],
             "score": (e.get("data") or {}).get("top_score"),
             "zones": e.get("zones") or [], "start_time": e["start_time"]}
            for e in sorted(evs, key=lambda x: -x["start_time"])[:12]
        ],
        "recent_reviews": [
            {"id": r["id"], "camera": r["camera"], "severity": r.get("severity"),
             "start_time": r["start_time"],
             "objects": (r.get("data") or {}).get("objects")}
            for r in rev[:6]
        ],
    }


def fmt_ts(ts):
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def page():
    s = summary()
    errors = []
    rows = []
    for name, c in s["cameras"].items():
        cls = "ok" if c["quality"] in ("excellent", "good", "fair") else "bad"
        rows.append(
            f"<tr><td>{html.escape(name)}</td><td>{c['camera_fps']}</td>"
            f"<td>{c['detection_fps']}</td><td class='{cls}'>{html.escape(str(c['quality']))}</td>"
            f"<td>{c['reconnects_last_hour']}</td></tr>")
    ev_rows = []
    for e in s["recent_events"]:
        ev_rows.append(
            f"<tr><td>{fmt_ts(e['start_time'])}</td><td>{html.escape(e['camera'])}</td>"
            f"<td><b>{html.escape(e['label'])}</b></td>"
            f"<td>{round(e['score'], 3) if e['score'] else '-'}</td>"
            f"<td>{html.escape(', '.join(e['zones'])) or '-'}</td>"
            f"<td><a href='/api/trace/{html.escape(e['id'])}'>trace</a></td></tr>")
    inc_rows = []
    for i, inc in enumerate(s["incidents"][:8]):
        inc_rows.append(
            f"<tr><td>{i + 1}</td><td>{html.escape(inc['label'])}</td>"
            f"<td>{html.escape(', '.join(inc['cameras']))}</td>"
            f"<td>{len(inc['event_ids'])}</td><td>{round(inc['top_score'], 3)}</td>"
            f"<td>{fmt_ts(inc['start'])}</td></tr>")
    rev_rows = []
    for r in s["recent_reviews"]:
        rev_rows.append(
            f"<tr><td>{fmt_ts(r['start_time'])}</td><td>{html.escape(r['camera'])}</td>"
            f"<td>{html.escape(str(r['severity']))}</td>"
            f"<td>{html.escape(', '.join(r['objects'] or []))}</td></tr>")
    labels = " ".join(f"<span class='chip'>{html.escape(k)}: {v}</span>"
                      for k, v in sorted(s["label_counts"].items()))
    err = "".join(f"<p class='err'>{html.escape(e)}</p>" for e in errors)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="10">
<title>VisionGuard ops dashboard</title>
<style>
 body{{font-family:system-ui,sans-serif;margin:24px;background:#0f1720;color:#e7eef5}}
 h1{{font-size:20px}} h2{{font-size:15px;margin-top:26px;color:#9fb3c8}}
 table{{border-collapse:collapse;width:100%;max-width:1000px}}
 th,td{{text-align:left;padding:5px 8px;border-bottom:1px solid #24313d;font-size:13px}}
 th{{color:#9fb3c8;font-weight:600}} .ok{{color:#5dd39e}} .bad{{color:#ff7b72}}
 .chip{{background:#1c2a36;border-radius:10px;padding:2px 8px;margin-right:6px;font-size:12px}}
 a{{color:#79c0ff}} .muted{{color:#8b9bb0;font-size:12px}}
</style></head><body>
<h1>VisionGuard operations dashboard</h1>
<p class="muted">Frigate {html.escape(str(s['version']))} &middot; generated {fmt_ts(s['generated_at'])} &middot;
auto-refresh 10 s &middot; events sampled {s['events_sampled']} &middot; review rows {s['review_rows']}</p>
{err}
<h2>Camera health</h2>
<table><tr><th>Camera</th><th>FPS</th><th>Detect regions/s</th><th>Quality</th><th>Reconnects/h</th></tr>
{''.join(rows)}</table>
<h2>Recent events {labels}</h2>
<table><tr><th>Start</th><th>Camera</th><th>Label</th><th>Score</th><th>Zones</th><th>Trace</th></tr>
{''.join(ev_rows)}</table>
<h2>Incidents (adjacent camera + same label + 15 s)</h2>
<table><tr><th>#</th><th>Label</th><th>Cameras</th><th>Events</th><th>Top score</th><th>Start</th></tr>
{''.join(inc_rows)}</table>
<h2>Recent review items</h2>
<table><tr><th>Start</th><th>Camera</th><th>Severity</th><th>Objects</th></tr>
{''.join(rev_rows)}</table>
<p class="muted">JSON: <a href="/api/summary.json">summary</a> &middot;
<a href="/api/incidents.json">incidents</a> &middot; <a href="/healthz">health</a></p>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def send(self, code, body, ctype="text/html; charset=utf-8"):
        raw = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):  # noqa: N802
        t0 = time.perf_counter()
        try:
            if self.path == "/":
                self.send(200, page())
            elif self.path == "/healthz":
                up = api_status("/version") == 200
                self.send(200 if up else 503,
                          json.dumps({"status": "ok" if up else "degraded",
                                      "frigate": "up" if up else "down",
                                      "dashboard_s": round(time.perf_counter() - t0, 3)}),
                          "application/json")
            elif self.path == "/api/summary.json":
                self.send(200, json.dumps(summary(), indent=2), "application/json")
            elif self.path == "/api/incidents.json":
                self.send(200, json.dumps(incident_groups(events(40)), indent=2),
                          "application/json")
            elif self.path.startswith("/api/trace/"):
                cid = self.path.split("/api/trace/", 1)[1].split("?")[0]
                body = trace(urllib.parse.unquote(cid))
                self.send(200 if body["found"] else 404, json.dumps(body, indent=2),
                          "application/json")
            else:
                self.send(404, json.dumps({"error": "not found"}), "application/json")
        except Exception as exc:  # noqa: BLE001
            self.send(503, json.dumps({"error": str(exc), "frigate": FRIGATE}),
                      "application/json")


if __name__ == "__main__":
    print(f"dashboard on http://127.0.0.1:{PORT} api={FRIGATE}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
