#!/usr/bin/env python3
"""Print motion statistics for one camera over a time window (last N seconds).

Usage: measure_motion.py [camera] [window_seconds]
Reads the running lab database (docker-config/frigate.db).
"""

import json
import sqlite3
import sys
import time

camera = sys.argv[1] if len(sys.argv) > 1 else "warehouse_cam"
window = int(sys.argv[2]) if len(sys.argv) > 2 else 120

db = "docker-config/frigate.db"
now = time.time()
t0 = now - window

conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
rows = conn.execute(
    "SELECT start_time, end_time, motion, motion_heatmap, stream_type FROM recordings "
    "WHERE camera = ? AND start_time > ? AND motion IS NOT NULL "
    "ORDER BY start_time",
    (camera, t0),
).fetchall()

main = [r for r in rows if r[4] == "main"]
boxes = [r[2] for r in main]
areas = [sum(json.loads(r[3]).values()) if r[3] else 0 for r in main]
print(f"camera={camera} window_s={window} segments={len(main)}")
if main:
    print(
        f"segments_with_motion={sum(1 for m in boxes if m and m > 0)}"
        f" motion_pct={100.0 * sum(1 for m in boxes if m and m > 0) / len(main):.0f}%"
    )
    # motion = number of motion boxes counted per segment
    print(
        f"motion_boxes mean={sum(boxes) / len(boxes):.1f} max={max(boxes):.0f}"
    )
    # motion_heatmap sum = motion pixel area proxy (16x16 grid, summed)
    print(
        f"motion_area    mean={sum(areas) / len(areas):.1f} max={max(areas):.0f}"
    )
    print(f"first_segment={main[0][0]:.2f} last_segment={main[-1][1]:.2f}")
else:
    print("no segments in window")
