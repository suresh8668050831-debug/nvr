# 10 - Terminal recordings (`.cast` files)

These are [asciinema](https://asciinema.org) recordings of the saved lab
evidence. Each file prints evidence files that are already saved in
`04-evidence/`, plus `REPORT.md`, `SETUP.md` and `docker ps`.

The recordings are **read-only**. They do not build Docker, start or stop a
container, or run a lab again. All lab results were made on 2026-12-12 and
2026-12-14.

## Play a recording

```bash
asciinema play 10-casts/m09_detector_truth.cast
```

You need `asciinema` 2.x. To install it: `pip install asciinema` or
`sudo apt install asciinema`.

## List of recordings

| File | What it shows |
|---|---|
| `00_evidence_index.cast` | Tree of `04-evidence/` and `INDEX.md` |
| `m01_inspect_video_file.cast` | Module 01: ffprobe output and negative cases |
| `m02_capability_map.cast` | Module 02: capability notes and source check results |
| `m03_requirement_matrix.cast` | Module 03: requirement matrix |
| `m04_worker_map.cast` | Module 04: worker map |
| `m05_orientation_pass.cast` | Module 05: orientation pass |
| `m06_lifecycle.cast` | Module 06: process list and startup log |
| `m07_synthetic_rtsp.cast` | Module 07: go2rtc restream and negative cases |
| `m08_motion_matrix.cast` | Module 08: motion experiment matrix |
| `m09_detector_truth.cast` | Module 09: detector scores and images |
| `m10_event_lifecycle.cast` | Module 10: event row, clip, review item |
| `m11_zones.cast` | Module 11: zone experiment set |
| `m12_evidence_bundle.cast` | Module 12: export, hashes, delete test |
| `m13_schema_lifecycle.cast` | Module 13: database drill and backup |
| `m14_api_suite.cast` | Module 14: 79 API cases |
| `m15_mqtt_drill.cast` | Module 15: MQTT drill and captures |
| `m16_feature_trace.cast` | Module 16: feature trace |
| `m17_notification_pipeline.cast` | Module 17: notification prototype results |
| `m18_extension_survey.cast` | Module 18: extension survey |
| `m19_correlation_prototype.cast` | Module 19: correlation prototype results |
| `m20_deployment.cast` | Module 20: compose stack and TLS checks |
| `m21_verifier_04.cast` | Module 21: verifier #4 cases |
| `m22_ops_dashboard.cast` | Module 22: dashboard data and trace |
| `m23_security_drill.cast` | Module 23: security findings |
| `m24_load_curve.cast` | Module 24: load curve and stats |
| `m25_disaster_recovery.cast` | Module 25: recovery report |
| `report.cast` | `REPORT.md` |
| `setup.cast` | `SETUP.md` |
| `docker_ps.cast` | `docker ps` of the lab stack |

## Limits

- The recordings show saved text. Images and the database show file type, size
  and SHA-256, not the picture itself.
- Large logs show their first 40 and last 15 lines. Full files are in
  `04-evidence/`.
- `docker ps` shows the state at record time (2026-12-14). The container up-time
  changes after a restart.
