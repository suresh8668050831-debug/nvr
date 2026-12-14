# Lab 10 - event lifecycle observation drill (Docker stack)

Event used: `1797078539.34294-hqi52s` (person, camera `warehouse_cam`).
Full bundle: `m10_event_lifecycle.json`.

## Step 1 - trigger and read the event

No person can walk in front of a synthetic RTSP source. The clip
`person-bicycle-car-detection.mp4` is replayed into the camera, so people, bicycles and
cars enter the frame. `GET /api/events` returns them:

```
event id            label   start      end        clip  snapshot
1797078539.34294-hqi52s person ... 1797078539 1797078547 yes   yes
```

## Step 2 - event rate (no event storm)

`m10_event_rate.txt`: 30 events in 10 minutes, 1-5 per minute, labels person 20 / car 10.
Each event ends a few seconds after the object leaves. The stationary-object classifier
could not be tested directly (the replay never holds an object still), so this is a rate
check only, not a stationary-classifier test.

## Step 3 - ID switch

Two people crossing is not controllable in this clip; the event `data.path_data` shows one
track path per event ID. ID-switch behaviour was NOT observed. Marked not verified.

## The five artefacts (same event id)

| Artefact | Where | Result |
|---|---|---|
| API JSON | `GET /api/events/1797078539.34294-hqi52s` | 200, zones, data.top_score 0.77 |
| DB row | `event` table, same id | present, see json |
| Snapshot file | `docker-media/clips/warehouse_cam-<id>-clean.webp` | exists |
| Clip | `GET /api/events/<id>/clip.mp4` | 200, 562757 bytes, cut from recordings on demand |
| Review item + thumb | `reviewsegment` id `1797078541.67574-5cplzb`, `/media/frigate/clips/review/thumb-warehouse_cam-1797078541.67574-5cplzb.webp` | both exist |

Times and scores agree across API and DB because the API reads the same row.

## Drifts seen against the handbook

1. `event.top_score` and `event.score` columns are **NULL** in 0.19. The score lives in the
   `data` JSON (`data.top_score = 0.7695`). Any SQL that selects `top_score` returns NULL.
2. `has_clip` no longer means "a clip file exists on disk". The clip is produced on demand
   from the recordings segments. No `<id>.mp4` file is stored.
3. Snapshots are gated by `snapshots.required_zones`: with `required_zones: [dock_person]`
   set, events outside that zone have `has_snapshot: false`.
4. Review items are created per alert/detection object; not every event gets one. Recent
   events (for example `1797079201.174426-6n2non`) had no review row.
