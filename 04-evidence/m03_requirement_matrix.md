# Lab 03 — Requirement matrix (warehouse)

Commit verified: `5cbfe3be` (VERSION 0.19.0, Makefile:4)

| # | Requirement | Native anchor (verified) | VisionGuard scope |
|---|-------------|--------------------------|-------------------|
| 1 | Alert on person after hours in dock/fence | `frigate/config/camera/objects.py` (`required_zones`, line 106); `frigate/config/camera/review.py` | Notification rule + escalation |
| 2 | Dock loitering detection | zone geometry `frigate/config/camera/zone.py`; object filters in `objects.py` | Dwell-time rule + case |
| 3 | High-value cage intrusion | `snapshots.py` (`required_zones`), `record.py` (`pre_capture`/`post_capture`) | Guard case management |
| 4 | Parking / perimeter vehicle | `frigate/config/camera/objects.py` label filters | Cross-camera correlation |
| 5 | Evidence retrieval and export | `frigate/api/export.py`; recordings retention `record.py` | Chain-of-custody audit |
| 6 | Central multi-site reporting | none found | **PROPOSAL** |
| 7 | SMS / voice escalation | none found | **PROPOSAL** |
| 8 | False-positive analytics | none found | **PROPOSAL** |

Negative check: a made-up anchor `guard_case_management` returns zero hits in
`frigate/` — rows 6–8 correctly have no native path and are marked PROPOSAL.

Evidence: `evidence/static_results.json` (LAB03 checks).
