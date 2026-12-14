# VisionGuard handbook — hands-on verification report

Date: 2026-12-14 (first run 2026-12-12; the 6 partial modules were executed on 2026-12-14)
Source document: `VISIONGUARD.pdf` (93 pages, 26 modules, 25 marked labs)
Frigate commit under test: **5cbfe3be** (`VERSION = 0.19.0`, `Makefile:4`)

## 1. What this host can and cannot run

| Capability | Status |
|---|---|
| Network (GitHub, PyPI) | OK |
| Git clone of Frigate at 5cbfe3b | OK |
| FFmpeg / FFprobe 7.0.2 (static, in `bin/`) | OK — not system-installed |
| RTSP server (MediaMTX 1.22.1, in `bin/mediamtx/`) | OK |
| Docker Engine 29.1.3 + Compose 2.40.3 | **OK** (user in `docker` group; this shell needs `sg docker`) |
| sudo / root | **absent** (password required) |
| MQTT broker | **OK** — container `mosquitto`, port 1883 |
| Running Frigate (Docker image built from source, 0.19.0) | **OK** — container `frigate`, port 5000 + 8971 |
| nginx inside the image / TLS on 8971 | **OK** — self-signed cert generated at boot |
| Web UI (built in the image from `web/`) | **OK** — served on 8971 behind login |
| Hardware acceleration | **absent** (no `/dev/dri`); CPU detector only |

The first run had no container runtime, so every lab that reads or drives a
**running** Frigate instance was marked **BLOCKED**. Docker access was granted
later. The image was built from the local source commit (`make local`, including
the React web UI build and nginx), and `docker-compose.yml` now runs `frigate` +
`mosquitto` with the handbook's volume, shm and port shape. Two synthetic RTSP
cameras (MediaMTX on 8654, fed by FFmpeg from a sample clip) replace real cameras.
`./bin/start_docker_lab.sh` and `./bin/stop_docker_lab.sh` run the stack. All nine
formerly blocked labs were then re-run, and their evidence is in
`evidence/labs_docker/`.

## 2. Result summary

- Static/source checks: **46 / 50 pass**; 4 failures are real handbook drift, not test errors.
- Lab 01 video probes: **3 / 3 positive**, **3 / 3 negative**.
- Lab 07 synthetic RTSP: **1 / 1 positive**, **3 / 3 negative**.
- Labs 17, 19, 21, 22 prototypes: **21 / 21 pass** (positive and negative cases).
- Executed with real output: **25 technical labs** (all except 26).
- Partially executed: **0 labs**. The 6 gaps from 2026-12-12 are closed:
  go2rtc service (07), dog/person replay (09), DB backup + erasure (13),
  79-case API suite (14), live dashboard (22), live auth attacks (23).
- Not executable by a single engineer: **1 lab** (26, role-play).
- Remaining limits: no browser UI check (HTTP + login only), no ID-switch or
  stationary-classifier observation, CPU detector only.
- Evidence index: `evidence/INDEX.md`.

## 3. Per-module status

| # | Lab | Status | Positive result | Negative result | Evidence |
|---|-----|--------|-----------------|-----------------|----------|
| 01 | Inspect a real video file | **PASS** | h264 1280x720 25/1 @78,707 bps; 360p @42,443 bps; HEVC 720p @53,217 bps | missing file, corrupt file, wrong-width assert all rejected | `m01_probe_720p.txt`, `m01_negative.txt` |
| 02 | Capability map | **PASS + drift** | 14 backends, comms files, 8971 docs, MIT, React `web/src` | 8978 absent; VERSION is not in `pyproject.toml` | `m02_capability_evidence.txt` |
| 03 | Requirement matrix | **PASS** | 8 rows, native anchors found | invented anchor `guard_case_management` has 0 hits | `m03_requirement_matrix.md` |
| 04 | Worker map | **PASS + drift** | 14 `start_*` methods, `multiprocessing`, shm bus, single `publish` | handbook says exactly 12 `start_*` | `static_results.*` |
| 05 | Orientation pass | **PASS + drift** | `FrigateApp`, webpush, 8971, 40 packages | no active CSP/frame header; "hardening" is overstated | `static_results.*` |
| 06 | Lifecycle observation | **PASS** | 40 processes in `ps`: nginx master+4 workers, go2rtc, 2 ffmpeg per camera, `frigate.detector:cpu`, `recording_manager`, `review_segment_manager`, `embeddings_manager`, `output`, `audio_manager`, `process:`/`capture:` per camera | restart gives new PIDs (detector 890 → 898) | `m06_lifecycle_ps.txt`, `m06_startup.log` |
| 07 | Synthetic RTSP camera | **PASS** | go2rtc 1.10.0 fell into a service on 8556: 1280x720 h264 restream, 100 frames decoded in 10.7 s, API shows producer + consumer, restart returns the stream | unknown stream 404, wrong port 8557 refused, dead upstream path 404 | `m07_go2rtc_service.txt`, `m07_go2rtc_decode.log`, `m07_go2rtc_negative.txt`; earlier `m07_streams.json`, `m07_negative.txt` |
| 08 | Motion experiment matrix | **PASS + drift** | mask cut motion area 10507 → 6573; threshold 3 raised area to 12830, threshold 30 lowered it to 9975; mask left half: 10 motion cells left vs 1423 right | white flash (YAVG 134 → 235) did NOT stop motion or events (`lightning_threshold` only recalibrates) | `m08_motion_matrix.md`, `m08_flash_brightness.txt` |
| 09 | Detector truth experiment | **PASS** | Real dog clip replayed into a temporary camera: 3 dog events at 0.740-0.750; real person clip: 12 person events at 0.705-0.769; direct model run on 9 real frames (husky dog 0.641-0.754); snapshot shows `dog: 75%` | 0 person events on the dog camera and 0 dog events on the person camera; puppy frames that score cat/chair never become dog events; small person frames misclassify as airplane/boat but the tracked clip still works | `m09_detector_truth.txt`, `m09_model_frames.txt`, `m09_model_frames.json`, `m09_dog_events.json`, `m09_person_events.json`, `m09_dog_event_snapshot.jpg`, `m09_stats.json` |
| 10 | Event lifecycle drill | **PASS + drift** | one event with 5 matching artefacts: API JSON, DB row, snapshot webp, clip (562 KB), review item | `top_score`/`score` columns NULL (value lives in `data`); no clip file on disk (cut on demand) | `m10_event_lifecycle.json`, `m10_event_notes.md`, `m10_sql.txt` |
| 11 | Zone experiment set | **PASS + drift** | zones fill event `zones`; `dock_person` 6/6 snapshots, outside 0 new snapshots | deleting a zone: hash changed, app started anyway, 6 events, 0 snapshots (silent failure) | `m11_zone_evidence.md`, `m11_required_zones.txt`, `m11_config_diff.txt` |
| 12 | Evidence assembly drill | **PASS + drift** | export via API: 5.59 MB, 82.17 s, h264 720p, sha256 saved | delete test: alerts/detections=0 deleted nothing (motion tier held them); all tiers 0 → 687 files/444 MB down to 4 files/2.8 MB | `m12_evidence_bundle.md`, `m12_evidence.sha256`, `m12_delete_test.txt` |
| 13 | Schema & lifecycle | **PASS** | Live DB: 15 tables, 41 migrations, integrity ok, 306 events; consistent sqlite backup (3.5 MB, sha256 saved); API delete removed 1 event and its snapshot/thumbnail/clip; restore brought 306 event rows back, 41 migrations, 1 user, and admin login 200 | wrong/missing event still 404; restore does not bring back the erased snapshot file (backup is DB-only) | `m13_db_drill.txt`, `m13_backup.sha256` |
| 14 | API verification suite | **PASS** | 79/79 cases on the live stack; 59 x 200, latency 2-2891 ms; TLS login 200 + cookie, profile 200 | 401 without cookie, 422 bad params, 404 bad ids, 405 wrong methods, 400 semantic search off, 500 go2rtc detail (no streams), 404 export without camera | `m14_api_suite.txt`, `m14_api_suite.json` |
| 15 | MQTT drill | **PASS** | retained `frigate/available online`; 5 event publishes in 40 s; full payload shape captured | broker stopped → MQTT disconnect + retry every 10 s; after restart 17 publishes in 20 s; 3 events created during the outage were never republished (no backfill) | `m15_mqtt_drill.txt`, `m15_capture_40s.txt`, `m15_capture_after.txt` |
| 16 | Feature trace drill | **PASS** | page → view → hook → `/events` handler | invented file rejected | `m16_feature_trace.md` |
| 17 | Notification pipeline | **PASS** | 5x duplicate storm → 1 row; cooldown 61 s → 2nd row | wrong camera, daytime, dog, broker outage all handled | `prototype_results.json` |
| 18 | Extension survey | **PASS** | detector ABC + Ollama plugin traced | no SMS plugin | `m18_extension_survey.md` |
| 19 | Correlation prototype | **PASS** | 2 cameras 8 s apart → 1 incident | 30 s gap, different label, non-adjacent → 2 incidents; bad summary rejected | `prototype_results.json` |
| 20 | Deployment lab | **PASS + drift** | compose up, 2 containers healthy, `/api/version` = 0.19.0-5cbfe3be, TLS 8971 login 200 / no cookie 401, 5000 internal, cameras 5 fps | `cap_drop: [ALL]` breaks s6 `chown`; `live` is not a valid input role in 0.19 | `m20_lab_evidence.md`, `m20_compose_ps.txt`, `m20_stats.json`, `m20_mqtt.txt` |
| 21 | Verifier #4 | **PASS (logic)** | golden person clip passes; API==DB | dog clip → no person; wrong zone → no hit; mismatch caught | `verifier_04/*.json` |
| 22 | Ops dashboard skeleton | **PASS** | Live dashboard on 8099: 2 cameras healthy, 40 events sampled (26 person, 14 car), 28 incidents, 6 review rows; trace resolved event→review→evidence (review linked, thumbnail/clip 200); a new event appeared in the 12 s refresh window | unknown trace id 404, unknown path 404; older event snapshot 404 (file expired) | `m22_dashboard_live.txt`, `m22_dashboard.html`, `m22_summary.json`, `m22_incidents.json`, `m22_trace.json` |
| 23 | Security drill | **PASS** | Live: 28 controls held — no-cookie 401, garbage/tampered JWT 401, spoofed internal-port header 401, path traversal 400, SQLi 401, viewer role 403 on admin routes, cookie HttpOnly+Secure+SameSite, secret files 600 | 10 findings: no login lockout/429, JWT still valid after logout, no CSP/X-Frame-Options/HSTS, self-signed cert, port 5000 + MQTT open on 0.0.0.0, anonymous MQTT publish, no broker auth | `m23_live_auth.txt`, `m23_live_auth.json`; earlier `m23_security_evidence.txt` |
| 24 | Load curve | **PASS + limit** | 1 → 3 cameras: detector 150% → 261% CPU, per-camera detection 30.4 → 23.2 regions/s; detect.fps 10 gave 10 fps camera but no more inference | CPU detector is the knee; inference ms did not rise (22.5 → 9.4), values noisy, no hwaccel | `m24_load_curve.md`, `m24_stats_c*.json` |
| 25 | Disaster recovery | **PASS** | 4 MB config backup, compose down + config removed, restore → API ready in 14 s, events 215 → 216, users intact, login 200, cameras reconnect | `kill -9` detector: PID 890 → 898, detection resumed | `m25_drill_report.md` |
| 26 | Dry-run the deal | **NOT RUN** | — | — | team role-play, not a technical step |

## 4. Handbook drift found (4 items)

1. **Lab 02 / 05: version location.** The handbook runs
   `grep -n "VERSION" pyproject.toml` and says `VERSION = 0.19.0`.
   At 5cbfe3b `pyproject.toml` has no VERSION line; the real value is
   `Makefile:4  VERSION = 0.19.0`.
2. **Lab 04: worker count.** The verification box says "All 12 `start_*`
   methods". The commit has **14**.
3. **Lab 05 / 23: nginx hardening.** `security_headers.conf` sets only
   `X-Content-Type-Options` and `Referrer-Policy`. It deliberately does **not**
   set CSP or `X-Frame-Options` (comment explains Home Assistant iframes).
   "Hardening applied at the nginx edge" overstates the file.
4. **Lab 05: package count.** "~35 packages" — actual `ls frigate/` = **40**.
   This one is approximate, so it is a note, not a defect.

### 4b. Drifts found only when the stack was run

These are new, found by the nine Docker labs. They do not change the 4 items above.

5. **Lab 10: `event.top_score` is NULL.** The column exists but 0.19 stores the score in
   the `data` JSON (`data.top_score`). A handbook-style SQL select on `top_score` returns
   NULL.
6. **Lab 10/12: `has_clip` is not a file.** No `<event_id>.mp4` exists on disk; the clip is
   cut from recordings on demand by `/api/events/<id>/clip.mp4`.
7. **Lab 10: not every event gets a review item.** Review rows were created for alert
   objects only.
8. **Lab 11: a deleted zone does not fail validation.** `required_zones` still named the
   missing zone, Frigate started normally, and snapshots silently stopped.
9. **Lab 20: `live` is not a valid input role.** Roles are `detect`, `record`,
   `record_sub`, `audio`.
10. **Lab 20: `cap_drop: [ALL]` breaks the image.** The s6 init needs `chown` on
   `/dev/shm/logs` and `/tmp/cache`.
11. **Lab 12: `GET /api/export` needs a camera argument.** Without it the answer is
   `{"success": false, "message": "Camera not found"}`.
12. **Lab 08/24: `detection_fps` is not frames per second.** It counts detection regions,
   so a 5 fps camera reports 30. The handbook uses it as a frame-rate signal.

### 4c. Drifts found in the 2026-12-14 re-run

13. **Lab 09: the low-motion clip was invisible at the handbook's motion threshold.**
    The husky close-up at threshold 25 produced 0 detections. At threshold 10 it produced
    3 dog events. Movement size matters more than object size for the detector to run.
14. **Lab 09: single-frame SSD truth is weak.** 3/9 checked frames scored the expected
    class above 0.5; 2 small-person frames became `airplane`/`boat`. The tracked pipeline
    still produced correct person events, so do not judge the detector from one frame.
15. **Lab 13: a DB backup does not include evidence files.** After API erase + DB restore,
    the event row was back (HTTP 200) but its snapshot file stayed 404. Back up
    `/media/frigate` with the database.
16. **Lab 14: several routes fail by feature gate, not by bad input.**
    `/api/events/search` returns 400 `Semantic search is not enabled` (it is off by
    default); `/api/recordings/unavailable` returns 500 if `cameras`/`after`/`before` are
    missing; `/api/export` without a camera is HTTP **404** `Camera not found`;
    `/api/go2rtc/streams/<name>` is 500 when the embedded go2rtc has no stream config.
17. **Lab 23: the live auth surface has gaps.** There is no login lockout or 429
    (5 rapid wrong passwords all return 401 in 120-361 ms). A JWT stays valid after
    logout (200), because logout only clears the cookie. CSP, X-Frame-Options and HSTS
    are absent by design. Port 5000 and the MQTT broker are published on 0.0.0.0, and the
    lab broker accepts anonymous publish. The TLS cert is self-signed.

## 5. Exact negative cases exercised

| Lab | Negative input | Expected | Observed |
|-----|----------------|----------|----------|
| 01 | missing file | probe fails | rc=1 |
| 01 | random bytes `.mp4` | probe fails | `moov atom not found`, rc=1 |
| 01 | assert 360p width=1280 | assert fails | width=640 |
| 02 | port 8978 | not found | not found |
| 03 | fake requirement anchor | 0 hits | 0 hits |
| 07 | wrong RTSP path | 404 | 404 |
| 07 | path with no publisher | 404 | 404 |
| 07 | wrong port 8555 | refused | refused |
| 07 | go2rtc unknown stream name | API 404, ffprobe fails | 404, rc=1 |
| 07 | go2rtc wrong port 8557 | refused | refused |
| 09 | dog clip on a person-tracking camera | no person event | 0 person events; 3 dog events |
| 09 | person clip on the dog camera | no dog event | 0 dog events; 12 person events |
| 09 | puppy frames classified cat/chair | no dog event | 0 dog events |
| 13 | erase event via API | row and files gone | row 306 -> 305; snapshot/thumb/clip 404 |
| 13 | restore DB only | event row back | 200; snapshot file still 404 |
| 14 | bad ids, bad params, wrong methods | 4xx | 404/422/405 as expected |
| 14 | export without camera | 4xx with message | 404 `Camera not found` |
| 23 | garbage / tampered JWT | 401 | 401 |
| 23 | SQLi in user or password | 401 | 401 |
| 23 | viewer calls admin routes | 403 | 403 |
| 23 | token reused after logout | rejected | 200 (finding) |
| 23 | unknown trace id (dashboard) | 404 | 404 |
| 13 | model `Incident` | 0 hits | 0 hits |
| 16 | invented `Review.tsx` | absent | absent |
| 18 | SMS plugin | absent | absent |
| 17 | wrong camera / daytime / dog / broker down | no notification except liveness | 1 liveness alert only |
| 19 | 30 s gap / label mismatch / non-adjacent | 2 incidents | 2 incidents |
| 19 | summary missing `summary` key | schema invalid | rejected |
| 21 | dog clip | no person event | passed |
| 21 | person outside dock zone | no hit | 0 hits |
| 21 | API row differs from DB row | mismatch caught | caught |
| 22 | unknown correlation ID | 0 rows | 0 rows |
| 23 | password in example config | 0 | 0 |
| 23 | committed private key | none | none |

## 6. What is still unverified

The 6 former gaps (07, 09, 13, 14, 22, 23) now have executed evidence. These limits
remain on this host:
- Browser rendering of the UI. No browser is installed. The Lab 22 dashboard was checked
  as HTML + HTTP, not viewed on screen. 8971 was checked by HTTP only (401 without a
  cookie, 200 after login).
- ID-switch observation (Lab 10) and the stationary-object classifier. The replay clip
  never holds an object still or makes two people cross on command.
- Real hand-waving into a camera (Lab 08); the clip's moving people stood in for it.
- Zone drawing "in the UI" (Lab 11); zones were written in YAML and confirmed through
  `/api/config`.
- Hardware acceleration and the 8-camera quote (Lab 24); no `/dev/dri`, CPU detector only.
- Ollama/local-LLM summary call (Lab 19 step 5; schema was validated with a stub).
- Team role-play and proposal pack (Lab 26).

## 7. Reproduce

```bash
cd ~/Downloads/visionguard-lab
python3 run_static_checks.py      # source labs, 50 checks
python3 run_prototype_labs.py     # labs 17/19/21/22, 21 checks
# Docker stack (image already built from source):
./bin/start_docker_lab.sh         # mediamtx + 2 camera publishers + compose up
sg docker -c "docker compose ps"
./bin/stop_docker_lab.sh
# video/RTSP:
export PATH=$PWD/bin:$PATH
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,bit_rate \
  -of default=nw=1 media/test_720p.mp4
```

# Labs 07, 09, 13, 14, 22, 23 (executed 2026-12-14)
./bin/go2rtc_service.sh start      # Lab 07 service on 8556
./bin/lab07_go2rtc.sh
./bin/lab09_detector_truth.sh      # needs the dog clip published as dog_replay
./bin/lab13_db_drill.py            # stops and restarts frigate for the restore
python3 bin/lab14_api_suite.py
./bin/dashboard_service.sh start   # Lab 22 on 8099
./bin/lab22_dashboard_live.sh
python3 bin/lab23_auth_attacks.py
```

All outputs are under `evidence/`; the per-module map is `evidence/INDEX.md`.
Raw command output is in `static_results.txt` and `static_results.json`.
