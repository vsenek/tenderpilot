"""Measure field recovery and literal citation grounding, including missing answers."""
import json
import re
from pathlib import Path
from engine import analyze

def normalize(value):
    return re.sub(r"[,\s]", "", value or "").lower()

def evaluate(rows):
    results = []
    for row in rows:
        result = analyze(row["text"], {"use_ai": False})
        field = result["fields"][row["field"]]
        evidence = field["evidence"]
        actual = normalize(field["value"])
        expected = normalize(row["expected"])
        ok = (expected == actual or (row["field"] == "deadline" and actual.startswith(expected)))
        grounded = bool(evidence and evidence in row["text"] and expected in normalize(evidence))
        results.append({**row, "actual": field["value"], "pass": ok and grounded})
    return results

if __name__ == "__main__":
    results = evaluate(json.loads(Path(__file__).with_name("evals.json").read_text()))
    print(json.dumps(results, indent=2, ensure_ascii=False))
    if not all(r["pass"] for r in results):
        raise SystemExit(1)
