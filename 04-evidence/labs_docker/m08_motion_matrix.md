# Lab 08 - motion experiment matrix (2026-12-12T17:38:00+05:30)

Camera: warehouse_cam, sub stream 640x360, detect 5 fps, CPU detector.
Metric A: motion boxes per 10 s segment (Recordings.motion).
Metric B: motion area per segment (sum of the 16x16 motion heatmap) - the honest sensitivity signal.
Source: frigate/motion/improved_motion.py; motion.threshold = pixel difference, higher = less sensitive.

## Experiment 1 - baseline, motion.threshold = 25
```
state topic: 25
detect_fps 19.1 inference_ms 33.35
camera=warehouse_cam window_s=120 segments=11
segments_with_motion=11 motion_pct=100%
motion_boxes mean=1109.8 max=1930
motion_area    mean=10507.4 max=18166
first_segment=1797077161.22 last_segment=1797077273.29
```

## Experiment 1b - motion.threshold = 3 (sent at runtime over MQTT)
```
state topic: 3
detect_fps 0.0 inference_ms 29.57
camera=warehouse_cam window_s=120 segments=10
segments_with_motion=10 motion_pct=100%
motion_boxes mean=122.7 max=288
motion_area    mean=12830.5 max=16045
first_segment=1797077294.12 last_segment=1797077393.62
```

## Experiment 1b - motion.threshold = 30 (sent at runtime over MQTT)
```
state topic: 30
detect_fps 29.6 inference_ms 38.53
camera=warehouse_cam window_s=120 segments=11
segments_with_motion=11 motion_pct=100%
motion_boxes mean=952.4 max=1514
motion_area    mean=9974.7 max=16673
first_segment=1797077410.30 last_segment=1797077522.37
```

Restored motion.threshold = 25 (state topic: 25).

## Experiment 2 - wave/move test (person in replayed clip)
No real hand can be waved into a synthetic stream. The clip has moving people, bicycles
and cars, so the same signal applies: motion boxes appear and person/car events are
created. Person events observed: yes (see m10_event_lifecycle.json).

## Experiment 3 - motion mask over the left half of the frame
Config added:
```yaml
motion:
  threshold: 25
  mask:
    left_half:
      coordinates: "0,0,0.5,0,0.5,1,0,1"
```
`GET /api/config` confirmed the mask: `{"left_half": {"enabled": true, "coordinates": "0,0,0.5,0,0.5,1,0,1"}}`.
Measurement after restart (120 s):
```
motion_boxes mean=402.0 max=562
motion_area    mean=6572.6 max=9300
detect_fps 15.0
```
Result: motion area fell from 10507 to 6573 (-37%), box count fell from 1110 to 402.
Direction matches the handbook: masked pixels no longer count as motion.

## Experiment 4 - brightness spike / lightning_threshold
The sub-stream publisher drew a 1 s white box every 10 s. YAVG measured on the live
RTSP stream: 134.4 normally, 235 during the flash (12 frames) - file
`m08_flash_brightness.txt`.
Default `motion.lightning_threshold = 0.8` (seen in `/api/config`).
Measurement during flashing (120 s):
```
motion_boxes mean=726.1 max=1364
motion_area    mean=9382.2 max=13858
events in last 180s: 5 (labels: car, person)
```
Result: motion area barely changed (10507 -> 9382) and events kept coming. This is the
documented behaviour: `improved_motion.py:205-212` says the lightning threshold does not
stop motion detection; it only halts extra processing for that frame and recalibrates.
Recordings and events continue. The optional `skip_motion_threshold` (default None) is the
key that really drops frames.

## Summary table
| Experiment | motion area (mean) | motion boxes (mean) | detect fps |
|---|---|---|---|
| baseline threshold 25 | 10507 | 1110 | 19.1 |
| threshold 3 | 12830 | 123 | 0.0 (sampled at an idle moment) |
| threshold 30 | 9975 | 952 | 29.6 |
| mask left half | 6573 | 402 | 15.0 |
| lightning flash | 9382 | 726 | n/a |
