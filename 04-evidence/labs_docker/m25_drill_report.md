# Lab 25 - disaster recovery drill (2026-12-12T18:48:16+05:30)

## 1. Backup of /config
```
backup file: backup/config-2026-12-12_1848.tgz  (4.0M)
docker-config/
docker-config/frigate.db-wal
docker-config/labelmap.txt
docker-config/.runtime_state.json.lock
docker-config/config.yml
```
events before: 215, users: [('admin:admin',)]

## 2. Destroy (compose down, config moved away)
 Container frigate  Stopping
 Container frigate  Stopped
 Container frigate  Removing
 Container frigate  Removed
 Container mosquitto  Stopping
 Container mosquitto  Stopped
 Container mosquitto  Removing
 Container mosquitto  Removed
 Network visionguard-lab_default  Removing
 Network visionguard-lab_default  Removed
docker-config renamed to docker-config.broken
config dir exists after destroy: no

## 3. Restore and start
restored from backup/config-2026-12-12_1848.tgz
 Network visionguard-lab_default  Creating
 Network visionguard-lab_default  Created
 Container mosquitto  Creating
 Container mosquitto  Created
 Container frigate  Creating
 Container frigate  Created
 Container mosquitto  Starting
 Container mosquitto  Started
 Container frigate  Starting
 Container frigate  Started
recovery time to API ready: 14 s

## 4. Verify
- version: 0.19.0-5cbfe3be
- events after restore: [{"id":"1797081520.531825-aeojl6","camera":"warehouse_cam","label":"person","zon...
- event count in DB: 216 (before: 215)
- users: [('admin', 'admin')]
- cameras: {'warehouse_cam': 5.1, 'warehouse_cam_hq': 5.1}
- TLS 8971: 401 without cookie
- login: 200

## 5. Kill -9 the detector process, watchdog recovery
detector pid before kill: 899
detector pid after watchdog restart: 
pid changed: yes
2026-12-12 18:49:20.599315835  [2026-12-12 18:49:20] watchdog.warehouse_cam         INFO    : Waiting for ffmpeg to exit gracefully...
2026-12-12 18:49:20.863551815  [2026-12-12 18:49:20] watchdog.warehouse_cam         INFO    : FFmpeg has exited
2026-12-12 18:49:21.018831460  [2026-12-12 18:49:21] watchdog.warehouse_cam_hq      INFO    : Terminating the existing ffmpeg process...
2026-12-12 18:49:21.019798376  [2026-12-12 18:49:21] watchdog.warehouse_cam_hq      INFO    : Waiting for ffmpeg to exit gracefully...
2026-12-12 18:49:21.368577425  [2026-12-12 18:49:21] watchdog.warehouse_cam_hq      INFO    : FFmpeg has exited
2026-12-12 18:49:36.767629565  [2026-12-12 18:49:36] frigate.detectors              WARNING : CPU detectors are not recommended and should only be used for testing or for trial purposes.

### Corrected kill test (second run)

The first reading raced the restart and returned an empty pid, so it was repeated:

```
detector pid before kill: 890  (kill -9 inside the container)
detector pid after restart: 898
detection resumed: inference 44.4 ms, warehouse_cam detect 2.85 fps and rising
```

Watchdog / detector log lines:
```
2026-12-12 18:48:38.363868055  [2026-12-12 18:48:38] frigate.detectors              WARNING : CPU detectors are not recommended and should only be used for testing or for trial purposes.
2026-12-12 18:49:36.767629565  [2026-12-12 18:49:36] frigate.detectors              WARNING : CPU detectors are not recommended and should only be used for testing or for trial purposes.
2026-12-12 18:50:34.216776807  [2026-12-12 18:50:34] frigate.detectors              WARNING : CPU detectors are not recommended and should only be used for testing or for trial purposes.
```
