# Data model
Existing response: `{at: ISO timestamp, rows: notice[], stale?: boolean}`. Existing per-workspace cache persists this object. Derived states: live, cached, unavailable, checking. No persisted fields added. New-today count is derived only from currently fresh rows and the existing per-workspace first-seen map.
