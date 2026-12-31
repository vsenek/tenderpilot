"""Render reserved test recipients only. No transport, API or customer data."""
import re
import json
from email.message import EmailMessage
from email.policy import SMTP
from email.parser import BytesParser
from pathlib import Path

CASES=[
 ("one@example.invalid","en",True),("ONE@example.invalid","en",True),
 ("two@example.invalid","ru",True),("blocked@example.invalid","ru",True),
 ("unknown@example.invalid","en",False),("invalid","en",True)]
SUPPRESSED={"blocked@example.invalid"}


def preview(directory,rows=CASES):
    target=Path(directory)
    target.mkdir(mode=0o700,parents=True,exist_ok=False)
    seen=set()
    counts=dict(preview=0,duplicate=0,suppressed=0,no_permission=0,invalid=0,sent=0)
    for email,lang,permission in rows:
        key=email.lower()
        if not re.fullmatch(r"[a-z0-9.-]+@example\.invalid",key) or lang not in ("en","ru"):
            counts["invalid"]+=1
        elif key in SUPPRESSED:
            counts["suppressed"]+=1
        elif permission is not True:
            counts["no_permission"]+=1
        elif key in seen:
            counts["duplicate"]+=1
        else:
            seen.add(key)
            msg=EmailMessage(policy=SMTP)
            msg["To"]=key
            msg["From"]="TenderPilot QA <pilot@example.invalid>"
            msg["Subject"]="[TEST] TenderPilot — "+("Разбор тендера" if lang=="ru" else "Bid review")
            msg["List-Unsubscribe"]="<mailto:stop@example.invalid>"
            msg.set_content(("Предлагаем проверить расчёт цены на открытом тендере. Для отказа ответьте «Стоп»."
                            if lang=="ru" else "Try pricing a public translation tender. Reply STOP to opt out."))
            raw=msg.as_bytes()
            parsed=BytesParser(policy=SMTP).parsebytes(raw)
            if parsed.defects or str(parsed['To'])!=key or not parsed.get_content().strip():
                raise ValueError("Invalid MIME")
            counts["preview"]+=1
            (target/f"{counts['preview']}-{lang}.eml").write_bytes(raw)
    (target/"summary.json").write_text(json.dumps(counts,indent=2))
    return counts

if __name__=="__main__":
    import sys
    print(preview(sys.argv[1]))
