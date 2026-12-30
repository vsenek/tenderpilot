"""Offline contrast between two ways of reading multiline notices."""
import json
from pathlib import Path
from evaluate import evaluate

rows = json.loads(Path(__file__).with_name("evals.json").read_text())
baseline = evaluate([{**r, "text": r["text"].splitlines()[0]} for r in rows])
candidate = evaluate(rows)
changes = []
for initial, revised in zip(baseline, candidate):
    if initial["pass"] != revised["pass"]:
        changes.append({"url": revised["url"], "field": revised["field"],
                        "before": initial["actual"], "after": revised["actual"]})
report = {"cases": len(rows), "first_line":sum(r["pass"] for r in baseline),
          "full_excerpt":sum(r["pass"] for r in candidate), "changes": changes,
          "regressions":sum(a["pass"] and not b["pass"] for a,b in zip(baseline,candidate))}
print(json.dumps(report, indent=2, ensure_ascii=False))
