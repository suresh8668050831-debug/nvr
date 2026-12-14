# Lab 12 - evidence assembly drill (Docker stack)

## Step 1 - artefacts on disk for an event

```
docker-media/clips/warehouse_cam-1797078539.34294-hqi52s-clean.webp     snapshot
docker-media/clips/thumbs/warehouse_cam/1797078539.34294-hqi52s.webp   thumbnail
docker-media/clips/review/thumb-warehouse_cam-1797078541.67574-5cplzb.webp  review thumb
docker-media/recordings/2026-12-12/12/warehouse_cam_hq/*.mp4          segments (10 s each)
```

## Step 2 - export via API

```
POST /api/export/warehouse_cam/start/1797079374/end/1797079454
body: {"source": "recordings", "name": "lab12_export"}
-> 202 {"success": true, "message": "Export queued.", "export_id": "warehouse_cam_gfhfla"}
```

Result file: `docker-media/exports/lab12_export_gfhfla.mp4`, 5591739 bytes,
h264 1280x720, duration 82.17 s. Exported a 80 s window.

`GET /api/export` (without a camera argument) answered `{"success": false, "message":
"Camera not found"}` in 0.19. This endpoint now needs a camera parameter - a drift.

## Step 3 - integrity hash

`m12_evidence.sha256`:

```
c8bce259f79eb80c4160e7329bcfedef2ff8498279cdcb2d3edd4919b72b57d5  docker-media/exports/lab12_export_gfhfla.mp4
```

Playable: ffprobe parsed the file and reported 82.17 s of h264 720p.

## Step 4 - delete test (retention)

The delete test ran in three passes (`m12_delete_test.txt`):

1. `record.alerts.retain.days: 0` and `record.detections.retain.days: 0`, restart:
   no file was deleted. The motion tier (`record.motion.days: 1`) still claimed every
   segment. First finding: the longest-retaining tier wins, so setting one tier to zero
   does not delete anything while another tier still keeps it.
2. `continuous.days: 0` for the hq camera: still nothing deleted, for the same reason.
3. `record.continuous.days: 0` and `record.motion.days: 0` (every tier zero), restart:
   ```
   before: 687 files, 444M
   after : 4 files, 2.8M
   oldest file age (min): 0.5
   ```
   Deletion works. Only the live segments stayed.

Retention was then restored to 1 day on every tier, and the running config confirmed it.

Note: the cleanup messages are logged at DEBUG level, so `docker logs frigate` (INFO)
shows no "deleting" lines. The evidence is the file counts before and after.
