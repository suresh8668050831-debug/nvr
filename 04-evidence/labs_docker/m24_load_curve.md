# Lab 24 - load curve measurement (2026-12-12)

CPU-only detector (ssdlite CPU model). Synthetic RTSP sources on port 8654, 640x360
detect stream per camera. Stats snapshots are `m24_stats_c1.json`, `m24_stats_c2.json`,
`m24_stats_c3.json`, `m24_stats_c3_fps10.json`.

| step | detect cameras | camera fps each | detection_fps each | detector CPU % | inference ms | frigate CPU % |
|---|---|---|---|---|---|---|
| 1 camera, detect.fps 5 | 1 | 5.1 | 30.4 | 150.3 | 22.5 | 32.6 |
| 2 cameras, detect.fps 5 | 2 | 5.0 | 27.6 | - | 15.4 | 35.2 |
| 3 cameras, detect.fps 5 | 3 | 5.0 | 23.2 / 25.0 / 24.8 | 260.9 | 9.4 | 27.5 |
| 3 cameras, detect.fps 10 | 3 | 10.1 | 18.6 / 27.6 / 27.4 | 185.5 | 9.7 | 16.4 |

## What the numbers say

- Camera capture rate stays at the configured value (5.0, then 10.1) in every step. The
  decode side is not the limit here; the CPU is idle enough to decode 3 streams.
- The detector process is the cost centre: 150% CPU for one camera, 261% for three. That is
  the CPU detector using more than two cores just for inference.
- `detection_fps` is NOT frames per second. In 0.19 it counts detection regions handled per
  second, so a 5 fps camera can report 30. It is useful for a before/after comparison only,
  not as a headroom number.
- Raising `detect.fps` from 5 to 10 doubled camera fps but per-camera detection work stayed
  around 19-28 regions/s. The detector is saturated, so extra frames did not turn into more
  inferences. This is the knee: one to three 640x360 cameras is near the CPU detector limit
  on this host.
- CPU numbers are noisy between runs (the looping clip has variable object counts). The
  inference ms values (22.5 / 15.4 / 9.4) fell rather than rose, so no latency creep was
  measured. Do not read the CPU percentages as a precise curve.

## Limits of this measurement

- No hardware acceleration: the host has no `/dev/dri` for this user, so FFmpeg decoded on
  the CPU and the detector is the CPU model.
- Only one synthetic source was shared by all cameras, so stream diversity is not tested.
- 8-camera extrapolation is therefore a model, not a measurement: 3 cameras already use
  2.6 CPU cores for inference, so 8 cameras need a GPU/EdgeTPU-class detector or more cores.

The extra cameras were removed after the test; the stack is back to 2 cameras.
