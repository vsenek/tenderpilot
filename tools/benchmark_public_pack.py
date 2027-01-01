"""Measure full public-document imports without network or real customer data.

The operator supplies independently reviewed expectations and actual manual time.
A missing attachment or unexpected/missing value is an explicit incomplete result.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ["PILOT_AI"]="0"
os.environ["PILOT_MODE"]="local"
os.environ.pop("OPENAI_API_KEY",None)
from server import prepare
from commercial import cost


def benchmark(case, root):
    files=[]
    for source in case["documents"]:
        path=(root/source["name"]).resolve()
        if path.parent!=root or not path.is_file():
            raise ValueError("Missing or nonlocal expected document: "+source["name"])
        if path.stat().st_size>4*1024*1024:
            raise ValueError("Document too large: "+source["name"])
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=source["sha256"]:
            raise ValueError("Document checksum mismatch: "+source["name"])
        files.append({"filename":path.name,"base64":base64.b64encode(raw).decode()})
    if not 1<=len(files)<=6 or sum(len(f["base64"]) for f in files)>5_592_408:
        raise ValueError("Public pack exceeds UI import limits; needs split and verified scope.")
    start=time.monotonic()
    result=prepare({"attachments":files,"use_ai":False})
    expected=case["fields"]
    actual={k:result["fields"][k]["value"] for k in expected}
    checks={k:(actual[k]==v) for k,v in expected.items()}
    checks["directions"]=set(result["directions"])==set(case["directions"])
    acceptance=bool(case.get("complete_pack",False) and all(checks.values()))
    report={"id":case["id"],"scope":case["scope"],"complete_pack":case.get("complete_pack",False),
            "fields":actual,"checks":checks,"directions":sorted(result["directions"]),
            "decision":result["decision"],"usage":result["usage"],
            "elapsed_seconds":round(time.monotonic()-start,3),"acceptance_passed":acceptance}
    if case.get("cost_inputs") is not None:
        report["measured_service_cost_eur"]=cost(result["usage"],**case["cost_inputs"])
    else:
        report["measured_service_cost_eur"]=None
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("documents",type=Path)
    a=p.parse_args()
    cases=json.loads(a.manifest.read_text())
    if not isinstance(cases,list) or not cases:raise SystemExit("No benchmark cases.")
    reports=[]
    for case in cases:
        try:report=benchmark(case,a.documents.resolve())
        except (ValueError,KeyError,OSError) as exc:
            report={"id":case.get("id"),"acceptance_passed":False,"error":str(exc)}
        reports.append(report)
    print(json.dumps(reports,indent=2,ensure_ascii=False))
    return 0 if all(r.get("acceptance_passed") for r in reports) else 2


if __name__=="__main__":
    raise SystemExit(main())
