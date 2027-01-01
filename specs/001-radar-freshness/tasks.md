# Tasks: Radar freshness indicator
- [x] T001 Prepare isolated branch, pinned CLI and Codex integration; store constitution and spec.
- [x] T002 [US1] Add freshness boundaries to `deadline-tests.mjs` and demonstrate RED on baseline.
- [x] T003 [US1] Add shared freshness rule and timer/label handling in `public/radar.js` (FR-001, FR-002).
- [x] T004 [US2] Reset stale new-today count, keep cache and first-seen state in `public/radar.js` (FR-003, FR-005).
- [x] T005 [US3] Add translations and cache-bust scripts in `public/app.js`, `public/index.html` (FR-004).
- [x] T006 [US1,US2,US3] Add `qa/radar_freshness.py` with deterministic real browser tests, including failure, recovery, expiry and RU/EN.
- [ ] T007 Run existing local regression tests and branch CI; record exact evidence and missing checks (SC-001–003).
- [ ] T008 Review implementation against FR-001–005, compare trial and prior flow, record convergence; no automatic merge.
