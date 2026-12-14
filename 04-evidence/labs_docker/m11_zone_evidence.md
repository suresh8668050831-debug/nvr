# Lab 11 - zone experiment set (Docker stack)

Camera: `warehouse_cam`. Zones were added in `docker-config/config.yml` and check by
`GET /api/config` after a restart. The Frigate web UI was not used because no browser is
installed on this host; the same YAML can be written by the UI's "save config" button.

## Step 1 - two zones

```yaml
zones:
  dock_person:
    friendly_name: Dock (person)
    coordinates: "0.5,0,1,0,1,1,0.5,1"
    objects: [person]
  fence_line:
    friendly_name: Fence line
    coordinates: "0,0.9,1,0.9,1,1,0,1"
    objects: [person, car]
```

`GET /api/config` returned both zones with `enabled: true`, `inertia: 3` and the object
filters above.

## Step 2 - walk / replay through each zone, event JSON

`GET /api/events` after 90 s (`m11_zones_events.txt`):

```
1797078715.758296-pahwop person zones ['dock_person', 'fence_line'] snap True
1797078705.591802-c130nl car    zones []                            snap True
1797078665.758428-wn0bm0 person zones ['dock_person']                snap True
1797078651.008725-fzl0ms car    zones ['fence_line']                snap True
1797078647.602977-71m2w9 person zones []                            snap True
```

Result: the `zones` field is filled per track. The `car` event shows `zones: []` for
`dock_person` because that zone lists `objects: [person]` only - the per-object-type
filter works. 5 of 10 events carried at least one zone.

## Step 3 - motion mask over an area, motion stays outside it

A motion mask over the left half was applied (see Lab 08):

```yaml
motion:
  mask:
    left_half:
      coordinates: "0,0,0.5,0,0.5,1,0,1"
```

Heatmap cells with motion in the masked window (10 segments of 10 s):

```
nonzero cells left half: 10   right half: 1423
```

Result: the masked half produced almost no motion (10 edge cells), the open half produced
1423 cells. The road/left area is ignored as intended.

## Step 4 - `snapshots.required_zones`

Positive run with `required_zones: [dock_person]` (`m11_required_zones.txt`):

```
in dock_person:      6 events, 6 snapshots
outside dock_person: 9 events, 3 snapshots   (the 3 are older events from before the restart)
newest rows: person ['dock_person', ...] snapshot True
             car    ['fence_line']        snapshot False
             person []                    snapshot False
```

Result: only objects that entered `dock_person` got a snapshot. Objects outside got none.

## Step 5 - malicious-config drill: delete a zone, audit the change

Hash before and after the deletion (`m11_config_hash_before.txt`, `m11_config_hash_after.txt`):

```
before: 4c0862b15162cf88d33ae0e5a28b4327c5d157077a92deb4e76b5bdf26c92857
after : c0aa557643b05c0647c08017f2e4e0667ed0c81a3e68307e52500a1b198ac412
```

Diff (`m11_config_diff.txt`) shows exactly the removed block:

```
55,59d54
<       dock_person:
<         friendly_name: Dock (person)
<         coordinates: "0.5,0,1,0,1,1,0.5,1"
<         objects:
<           - person
```

Frigate 0.19 DID NOT fail validation. It started with `zones: [fence_line]` and
`snapshots.required_zones: [dock_person]`. In 75 s it produced 6 events and 0 snapshots:

```
after zone deletion - events: 6 snapshots: 0
  person ['fence_line'] snapshot False
  car    ['fence_line'] snapshot False
```

This is the silent-failure case the handbook warns about: a deleted zone disables evidence
capture with no error. Only an external config-diff audit (hash + diff above) shows it.

The config was restored from the backup copy and the new hash matches the "before" hash.
