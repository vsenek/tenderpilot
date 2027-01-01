# Feature Specification: Radar freshness indicator

**Feature Branch**: `pilot/speckit-trial-20270101`  
**Created**: 2027-01-01  
**Status**: Trial scope (review before merge)

## User Scenarios & Testing

### US1 – Distinguish current TED notices from cached notices (P1)
As a translation agency user, I can see whether the TED feed is current and when it was retrieved, so a failed refresh or incorrect timestamp cannot look like current data.

**Independent test**: Open the actual radar against a fixed synthetic clock and controlled TED response; check labels, row visibility and counts.

1. Given a valid non-stale response less than 15 minutes old and timestamp no more than five minutes ahead of the browser clock, show “TED live”, count and exact UTC timestamp, and include rows in active filters.
2. Given a stale flag, a snapshot at least 15 minutes old, or a timestamp more than five minutes ahead, show “Cached TED”, count and timestamp; rows appear only under Cached TED (excluding independently imported copies).
3. If the last valid live feed becomes too old or too far ahead because the clock moves, demote on the existing periodic check (within 30 seconds in the foreground).
4. If refresh fails, show “TED unavailable”; previously fetched rows stay available under Cached TED. Never claim they are fresh.

### US2 – Keep the new-today indicator truthful (P1)
When no live feed is available, the new-today count must be zero and no live rows are visible in that view. Restoring a fresh feed recalculates eligible new rows without resetting prior first-seen dates.

**Independent test**: Load one eligible fresh notice; switch to a stale or failing response; confirm zero and no row, then restore the live response.

### US3 – Read the same status in Russian and English (P2)
Changing the language translates the source labels and new-today labels without changing count or time. Retain the UNGM archive link/status and existing layout at supported widths.

**Independent test**: Switch EN/RU at 390px and 1440px; verify both labels, counts and no horizontal overflow.

## Functional requirements
- **FR-001**: Show explicit source status, count and UTC ISO timestamp for a valid snapshot; preserve archive context.
- **FR-002**: Freshness holds only for age ∈ [-300000,900000) ms, no stale flag, valid data; re-evaluate on periodic checks. Boundary 5 minutes ahead is permitted for clock skew. Invalid timestamps follow failed-refresh behavior.
- **FR-003**: Never show a stale/failing snapshot in active/TODAY filters; preserve cached access and imported documents; reset the new-today count.
- **FR-004**: Translate all new status labels consistently in RU/EN, using safe text rendering.
- **FR-005**: No network, server, pricing, deadline, database, permissions or routing changes. Preserve existing cadence, per-workspace saved estimates, first-seen map, imports and unsaved inputs in expanded unaffected cards.

## Success criteria
- **SC-001**: All deterministic boundary, stale-flag, malformed timestamp and failure cases pass.
- **SC-002**: Browser-level fresh → stale → recovered → failure and expiry tests pass, including EN/RU and 390/1440 viewports.
- **SC-003**: Existing tests pass; no production deployment or real data writes.

## Assumptions
Five-minute tolerance matches the monitoring policy; 15-minute freshness and 30-second periodic check already exist. The timestamp is the feed snapshot, not the publication date of individual notices. No requirement for automatic background tabs or for proving business-level coverage.
