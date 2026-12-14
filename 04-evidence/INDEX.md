# VisionGuard lab - evidence index

Updated: 2026-12-14. Frigate commit **5cbfe3be** (VERSION 0.19.0).
All paths are relative to `~/Downloads/visionguard-lab`.

Status values: **PASS** = executed on this host with saved output.
**PASS (limit)** = executed, with the stated host limit. **NOT RUN** = team
role-play, no technical step.

## All 25 technical modules

| # | Module | Status | Evidence | What the files show |
|---|--------|--------|----------|---------------------|
| 01 | Inspect a real video file | PASS | `evidence/m01_probe_720p.txt`, `m01_negative.txt` | ffprobe on 720p/360p/HEVC; missing, corrupt, wrong-width cases |
| 02 | Capability map | PASS | `evidence/m02_capability_evidence.txt`, `static_results.*` | 14 detector backends, comms files, 8971 docs, MIT, React UI |
| 03 | Requirement matrix | PASS | `evidence/m03_requirement_matrix.md` | 8 requirement rows; invented anchor rejected |
| 04 | Worker map | PASS | `evidence/static_results.txt`, `static_results.json` | 14 `start_*` methods, shm bus, single publish |
| 05 | Orientation pass | PASS | `evidence/static_results.*` | app entry points, webpush, 40 packages, nginx headers |
| 06 | Lifecycle observation | PASS | `evidence/labs_docker/m06_lifecycle_ps.txt`, `m06_startup.log` | 40 processes; detector restart changes PID 890 -> 898 |
| 07 | Synthetic RTSP camera / go2rtc restream | PASS | `evidence/labs_docker/m07_go2rtc_service.txt`, `m07_go2rtc_decode.log`, `m07_go2rtc_negative.txt`; earlier `evidence/m07_streams.json`, `m07_negative.txt` | go2rtc 1.10.0 service on 8556, 1280x720 h264 restream, 100 frames decoded, restart, 404 / refused negatives |
| 08 | Motion experiment matrix | PASS | `evidence/labs_docker/m08_motion_matrix.md`, `m08_*_raw.txt`, `m08_flash_brightness.txt` | mask cut area 10507 -> 6573; threshold sweep; white flash did not stop events |
| 09 | Detector truth experiment | PASS | `evidence/labs_docker/m09_detector_truth.txt`, `m09_model_frames.txt`, `m09_model_frames.json`, `m09_dog_events.json`, `m09_person_events.json`, `m09_dog_event_snapshot.jpg`, `m09_stats.json`, `m09_dog_event_detail.json` | real dog clip: 3 dog events 0.74-0.75; person clip: 12 person events 0.70-0.77; 0 cross-label; below-threshold frames rejected |
| 10 | Event lifecycle drill | PASS | `evidence/labs_docker/m10_event_lifecycle.json`, `m10_event_notes.md`, `m10_sql.txt`, `m10_event_rate.txt` | event row, snapshot, clip, review item, API JSON; `top_score` NULL |
| 11 | Zone experiment set | PASS | `evidence/labs_docker/m11_zone_evidence.md`, `m11_zones_events.txt`, `m11_config_diff.txt`, `m11_required_zones.txt`, `m11_config_hash_*.txt` | zones fill events; mask/zone change; deleted zone fails silently |
| 12 | Evidence assembly drill | PASS | `evidence/labs_docker/m12_evidence_bundle.md`, `m12_delete_test.txt`, `m12_evidence.sha256`, `m12_export_request.txt` | export 5.59 MB, sha256; tier delete test 687 files -> 4 |
| 13 | Schema and lifecycle | PASS | `evidence/labs_docker/m13_db_drill.txt`, `m13_backup.sha256` | 15 tables, 41 migrations, event delete via API, sqlite backup + restore, integrity ok |
| 14 | API verification suite | PASS | `evidence/labs_docker/m14_api_suite.txt`, `m14_api_suite.json` | 79/79 cases, codes and latency; TLS login chain |
| 15 | MQTT drill | PASS | `evidence/labs_docker/m15_mqtt_drill.txt`, `m15_capture_40s.txt`, `m15_capture_after.txt`; `evidence/m15_mqtt_capture.txt` | retained availability; 5 publishes/40 s; outage and no backfill |
| 16 | Feature trace drill | PASS | `evidence/m16_feature_trace.md` | page -> view -> hook -> `/events` handler; invented file rejected |
| 17 | Notification pipeline | PASS | `evidence/prototype_results.json` | dedup storm 5 -> 1; cooldown; wrong camera / label / time / broker cases |
| 18 | Extension survey | PASS | `evidence/m18_extension_survey.md` | detector ABC + Ollama plugin; no SMS plugin |
| 19 | Correlation prototype | PASS | `evidence/prototype_results.json` | 2 cameras 8 s apart -> 1 incident; gap/label/adjacency rejected |
| 20 | Deployment lab | PASS | `evidence/labs_docker/m20_lab_evidence.md`, `m20_compose_ps.txt`, `m20_stats.json`, `m20_mqtt.txt` | compose up, 2 containers, version, TLS 401/200, cameras |
| 21 | Verifier #4 | PASS | `evidence/verifier_04/*.json`, `evidence/prototype_results.json` | golden person clip; dog clip no person; zone miss; API/DB match |
| 22 | Ops dashboard | PASS | `evidence/labs_docker/m22_dashboard_live.txt`, `m22_dashboard.html`, `m22_summary.json`, `m22_incidents.json`, `m22_trace.json` | live dashboard on 8099; 2 cameras, 40 events, 28 incidents; trace event -> review -> evidence; data refresh |
| 23 | Security drill | PASS | `evidence/labs_docker/m23_live_auth.txt`, `m23_live_auth.json`; earlier `evidence/m23_security_evidence.txt` | 28 controls held, 10 findings: no lockout, JWT valid after logout, no CSP/HSTS, self-signed cert, 5000 exposed, anonymous MQTT |
| 24 | Load curve | PASS (limit) | `evidence/labs_docker/m24_load_curve.md`, `m24_stats_c*.json` | 1 -> 3 cameras; CPU detector knee; no hwaccel |
| 25 | Disaster recovery | PASS | `evidence/labs_docker/m25_drill_report.md` | config backup/restore, 14 s ready, events preserved, detector kill -9 restart |
| 26 | Dry-run the deal | NOT RUN | - | team role-play; no technical evidence |

## Live logs and service files

| Item | Path |
|------|------|
| go2rtc service launcher | `bin/go2rtc_service.sh` (pid `bin/run/go2rtc.pid`, log `logs/go2rtc.log`) |
| Dashboard launcher | `bin/dashboard_service.sh` (pid `bin/run/dashboard.pid`, log `logs/dashboard.log`) |
| Lab 07 script | `bin/lab07_go2rtc.sh` |
| Lab 09 script | `bin/lab09_detector_truth.sh`, model replay `bin/lab09_model_check.py` |
| Lab 13 script | `bin/lab13_db_drill.py` |
| Lab 14 script | `bin/lab14_api_suite.py` |
| Lab 22 script | `bin/lab22_dashboard_live.sh` |
| Lab 23 script | `bin/lab23_auth_attacks.py` |
| Database backup from Lab 13 | `backup/lab13_frigate_backup.db` |

## Host limits attached to this evidence

- No browser: Lab 22 page checked as HTML and HTTP, not viewed on screen.
- CPU detector only (no `/dev/dri`): no hardware acceleration run.
- Cameras are looping clips: no live hand-wave, no person ID switch, no
  stationary-object classifier run.
- Lab 24 curve covers 1-3 cameras; the 8-camera figure is a model, not a
  measurement.
- Docker image `frigate:latest` was already built and was not rebuilt.
