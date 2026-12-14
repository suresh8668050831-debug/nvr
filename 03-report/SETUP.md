# VisionGuard / Frigate lab setup

Date: 2026-12-12 (updated 2026-12-14: labs 07, 09, 13, 14, 22, 23 now run)
Evidence map: `evidence/INDEX.md`
Host: Ubuntu 24.04, user `balamanivannan`, no root.
Frigate source: `src/frigate` at `5cbfe3be` (VERSION 0.19.0).
Lab evidence for the running stack: `evidence/labs_docker/`.

## 1. What runs now

Docker works on this host. The user is in the `docker` group, but a shell started
before that change does not see it. Every docker command here goes through
`sg docker -c "..."`. A new login shell does not need that.

Two containers run:

| Container | Image | Ports |
|---|---|---|
| `frigate` | `frigate:latest`, built from `src/frigate` | 5000, 8971, 8554, 8555/tcp+udp |
| `mosquitto` | `eclipse-mosquitto:2.0` | 1883 |

The image was built with `make local` (target `frigate`). That build includes the
React web UI (`web/` → `node:20`), nginx built from source, go2rtc, FFmpeg,
sqlite-vec and the Python wheel set. The image is 8.0 GB on disk.

The build needs the `buildx` plugin, which was not installed:

```bash
docker pull docker/buildx-bin:latest
docker create --name bx --entrypoint /buildx docker/buildx-bin:latest help
docker cp bx:/buildx ~/.docker/cli-plugins/docker-buildx
chmod +x ~/.docker/cli-plugins/docker-buildx
docker buildx create --name vg --driver docker-container --use
docker buildx inspect --bootstrap vg
cd src/frigate && sg docker -c "make local"
```

## 2. Start and stop

```bash
cd ~/Downloads/visionguard-lab
./bin/start_docker_lab.sh     # synthetic cameras + compose up
./bin/stop_docker_lab.sh      # compose down + stop the cameras
sg docker -c "docker compose ps"
```

`start_docker_lab.sh` starts:

- MediaMTX 1.22.1 on port **8654** (it reads `MTX_RTSPADDRESS`, not flags).
- Two FFmpeg publishers that loop `media/person-bicycle-car-detection.mp4`:
  one 640x360 sub stream, one 1280x720 hq stream.
- `docker compose up -d`, then it waits for `/api/version`.

Port 8654 is used because Frigate's own RTSP restream holds 8554.

Do not rebuild the image: `frigate:latest` was built from this source commit.
A host restart stops the MediaMTX/FFmpeg publishers but keeps the containers.
Run `./bin/start_docker_lab.sh` again when `/api/stats` shows `unusable` cameras.

Extra services for the executed labs (both are optional, pidfile based):

```bash
./bin/go2rtc_service.sh start     # Lab 07 restream, API 1984, RTSP 8556
./bin/go2rtc_service.sh stop
./bin/dashboard_service.sh start  # Lab 22 dashboard, http://127.0.0.1:8099
./bin/dashboard_service.sh stop
```

## 3. Config and folders

| Path | Role in container |
|---|---|
| `docker-config/` | `/config`: `config.yml`, `labelmap.txt`, `audio-labelmap.txt`, `model_cache/`, `frigate.db` |
| `docker-media/` | `/media/frigate`: `clips/`, `recordings/`, `exports/` |

Cameras:

- `warehouse_cam` - detect 640x360 at 5 fps on the sub stream, record on the hq
  stream. Two zones: `dock_person`, `fence_line`.
- `warehouse_cam_hq` - record only, 1280x720.

`snapshots.required_zones` is `["dock_person"]`, so only objects that enter that
zone get a snapshot.

## 4. Ports and auth

- `5000` - internal nginx listener, no auth. Lab commands use this port.
- `8971` - TLS with a self-signed cert made at first boot
  (`O = FRIGATE DEFAULT CERT`). Auth is on: a request without a cookie gets 401,
  `POST /api/login` with the admin password gets 200.
- `8554` - Frigate RTSP restream, `8555` - WebRTC.

Admin login for this lab box: user `admin`, password in
`backup/admin-password.txt` (it was printed once in `docker logs frigate`).

The handbook's `cap_drop: [ALL]` is **not** used. The image's s6 init needs
`chown` on `/dev/shm/logs` and `/tmp/cache`, and with ALL dropped the container
logged `Operation not permitted` and failed. `no-new-privileges: true` is kept.

## 5. Checks that passed

| Check | Result |
|---|---|
| `docker ps` | `frigate` healthy, `mosquitto` up |
| `GET /api/version` | `0.19.0-5cbfe3be` |
| `/api/config`, `/api/stats`, `/api/events` | 200 |
| Cameras | 5.0-5.1 fps each, detection running |
| Events | person / car events with clips and snapshots |
| MQTT | `frigate/events`, `frigate/available`, state topics captured |
| TLS 8971 | 401 without cookie, 200 after login |
| Web UI | built into the image; served on 8971 (HTTP check only, no browser) |
| go2rtc restream (Lab 07) | 1.10.0 service, 1280x720 h264 on 8556, 100 frames decoded |
| Dog vs person replay (Lab 09) | 3 dog events 0.74-0.75; 12 person events 0.71-0.77; 0 cross-label |
| DB backup + erase (Lab 13) | backup integrity ok; delete removes event; restore returns row, not the snapshot file |
| API suite (Lab 14) | 79/79 cases, codes and latency saved |
| Live dashboard (Lab 22) | HTML + JSON on 8099, live camera/event/incident data, trace works |
| Live auth attacks (Lab 23) | 28 controls held, 10 findings (see REPORT.md 4c) |

## 6. Handbook drifts

The 4 source drifts are in `REPORT.md` section 4:

1. `VERSION` is in `Makefile:4`, not `pyproject.toml`.
2. 14 `start_*` methods, not 12.
3. `security_headers.conf` sets no CSP and no `X-Frame-Options`.
4. `frigate/` has 40 packages, not ~35.

Running the stack showed 8 more (REPORT.md section 4b). The ones that change a
lab command:

5. `event.top_score` is NULL; the score is in the `data` JSON.
6. `has_clip` does not mean a file exists; the clip is cut from recordings on
   demand.
7. A zone deleted while `required_zones` names it does not fail validation.
   Snapshots stop with no error.
8. `live` is not a valid input role. Use `detect`, `record`, `record_sub` or
   `audio`.
9. `cap_drop: [ALL]` breaks the image init.
10. `GET /api/export` needs a camera argument.
11. `detection_fps` in `/api/stats` counts detection regions, not frames.

The 2026-12-14 re-run added 5 more (REPORT.md section 4c): a high motion
threshold hid the small dog movement, single-frame detector truth is weak, a DB
backup does not include evidence files, several API routes fail by feature gate,
and the live auth surface has no login lockout and keeps JWTs valid after logout.

## 7. What is still missing

All 25 technical modules now have executed evidence. These host limits remain:

| Item | Why | Effect |
|---|---|---|
| Browser UI check | no browser on the host | UI and dashboard verified by HTML/HTTP only; screens not viewed |
| Hardware acceleration | no `/dev/dri` access for this user | CPU detector only |
| Real camera behaviour | the source is a looping clip | no hand-waving, no ID switch, no stationary object test |
| 8-camera curve | measured 1-3 cameras only | the 8-camera figure is a model, not a measurement |

Lab 09 uses two CC0 clips from Wikimedia Commons: `Howling Husky Dog.webm`
(dog) and the existing person/bicycle/car clip. The replay camera was added to
`config.yml` for the run, then removed and the container restarted. Its motion
threshold was 10; at 25 the small dog motion produced no detections.

Lab 22's dashboard is `bin/dashboard_live.py` (server-rendered, no extra
packages). Lab 23 creates a temporary viewer user to test RBAC and deletes it
at the end.

## 8. Old native setup (no longer used)

Before Docker worked, Frigate ran from source with a Python venv, static FFmpeg,
go2rtc and an unpacked mosquitto. Those scripts are still in `bin/`
(`start_lab.sh`, `stop_lab.sh`, `nginx_stub.py`) and the folders `frigate-config/`
and `frigate-media/` hold that run's data. The Docker stack is a separate set of
folders and ports. Both must not run at the same time - they fight for 5000 and
1883.
