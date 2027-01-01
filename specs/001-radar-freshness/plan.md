# Implementation Plan: Radar freshness indicator
**Branch**: `pilot/speckit-trial-20270101` | **Date**: 2027-01-01 | **Spec**: [spec.md](spec.md)

## Summary
Use one shared freshness rule on refresh and timer; render explicit status/count/timestamp with existing i18n and clear the new-today count when the feed is no longer live.

## Technical context
Existing plain JavaScript frontend and browser storage; Python Playwright tests and Node 24, no new product dependencies. Preserve the existing API and data model. Test with fixed clocks and intercepted public-style synthetic responses.

## Constitution check
PASS on design: read-only same-origin snapshot; no changes to authentication, sandbox, data storage shape, pricing, external requests or deployment. Use separate branch and offline fixtures. No self-certification of commercial release.

## Project structure
- `public/radar.js`: source state and count; export pure freshness rule for Node tests.
- `public/app.js`: status translations.
- `public/index.html`: cache-bust affected existing script assets.
- `deadline-tests.mjs`: add deterministic source freshness boundaries.
- `qa/radar_freshness.py`: real browser entry point with fixed-clock, stale/recovery/error and expiry cases.
- `.github/workflows/verify.yml`: include trial branch in ordinary CI, no new credentials or actions.

## Research and design
See [research](research.md), [data model](data-model.md), [UI contract](contracts/radar-freshness.md), [quickstart](quickstart.md).

## Complexity tracking
None. Existing polling and cache filters are reused.
