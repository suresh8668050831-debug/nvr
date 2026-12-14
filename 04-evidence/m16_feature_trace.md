# Lab 16 — Feature trace: Review screen

Verified chain at commit `5cbfe3be`.

1. Screen: `web/src/pages/Events.tsx` (route page).
2. View: `web/src/views/events/` (review/event views).
3. Type: `web/src/types/review.ts` -> `ReviewSegment` {id, camera, severity,
   start_time, end_time?, thumb_path, has_been_reviewed, data}.
4. Data hook: `web/src/hooks/use-api-filter.ts` (`useApiFilter`).
5. Backend routes: `frigate/api/event.py` line 96 `"/events"`;
   review auth paths in `frigate/api/auth.py` lines 114–115 (`/review`, `/reviews/`).
6. Handler files exist: `frigate/api/event.py`, `frigate/api/media_auth.py`.

Negative check: invented file `web/src/views/Review.tsx` does not exist —
no invented path appears in this trace.

Evidence: `evidence/static_results.json` (LAB16 checks).
