# Research
- Radar originally checked absolute time difference <15 minutes; this can accept a timestamp 14 minutes in the future. Monitor allows five minutes of skew. Use one browser rule with the existing 15-minute upper age bound.
- The timer only checked older timestamps and did not update the existing new-today option when fresh became false. Centralize status rendering and reset count whenever the stale state is drawn.
- A stale snapshot still belongs in the existing dedicated cache filter; do not delete, relabel as live or clear estimates. Error preserves the previously cached snapshot. No new request or store.
- The existing translator splits labels on “ · ”; use separately translated status tokens, a numeric element and ISO timestamp. No dynamic HTML.
