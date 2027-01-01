# UI contract
Given valid snapshot and browser time, live iff stale is false/absent and -300000 <= now - timestamp < 900000. UI status tokens are TED live / Cached TED / TED unavailable / existing checking and archive text. Valid snapshot count is the raw number of rows; new-today count is eligible fresh rows first seen today, or zero. Invalid response follows existing error handling; cached filter is still accessible. Language switches do not alter status or numbers. The visible foreground timer re-evaluates at most every 30 seconds.

Snapshot timestamps accept Python ISO timestamps with up to six fractional digits; normalize to browser millisecond precision, without changing tender cutoff validation.
