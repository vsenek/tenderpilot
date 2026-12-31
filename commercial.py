"""Public notices only. Cost rates are operator input, never customer margins."""
import os, re, time, json
from decimal import Decimal as D, ROUND_HALF_UP
from datetime import datetime, timezone
from pathlib import Path

from engine import pairs

def enrich(result,parts,elapsed):
    text='\n'.join(parts)
    directions=pairs(text)
    result['directions']=directions
    rules=re.compile(r'\b(?:must|shall|required|mandatory|eligibility|ISO\s*\d|minimum experience)|требован|обязан|необходим|должен',re.I)
    result['conditions']=[dict(document=i,quote=line.strip()[:360]) for i,p in enumerate(parts,1)
                          for line in p.splitlines() if rules.search(line)][:20]
    for field in result['fields'].values():
        field['documents']=[i for i,p in enumerate(parts,1) if field.get('evidence') and field['evidence'] in p]
    result['usage']={'files':len(parts),'characters':len(text),'ms':round(elapsed*1000)}
    return result

def cost(usage,seconds,external,rate,fixed,compute):
    values=[D(str(v)) for v in (seconds,external,rate,fixed,compute)]
    if not all(v.is_finite() and 0<=v<=1000000 for v in values):raise ValueError("Invalid costs")
    seconds,external,rate,fixed,compute=values
    return str((fixed+external+seconds*rate/3600+D(usage['ms'])*compute/1000).quantize(D('.0001'),rounding=ROUND_HALF_UP))

if __name__=='__main__':
    import argparse
    from maintenance import database
    p=argparse.ArgumentParser(description="Operator-only cost by review, EUR. External includes model and OCR invoices.")
    for name in ['id','seconds','external','rate','fixed','compute']:p.add_argument('--'+name,required=True)
    a=vars(p.parse_args())
    rid=a.pop('id')
    with database(os.environ['PILOT_DB']) as db:
        row=db.execute('SELECT result FROM reviews WHERE id=?',(rid,)).fetchone()
        if not row:raise SystemExit('Unknown review')
        use=json.loads(row[0])['usage']
        amount=cost(use,**a)
        db.execute('CREATE TABLE IF NOT EXISTS costs(id TEXT PRIMARY KEY, inputs TEXT, eur TEXT, FOREIGN KEY(id) REFERENCES reviews(id) ON DELETE CASCADE)')
        db.execute('INSERT OR REPLACE INTO costs VALUES(?,?,?)',(rid,json.dumps(dict(a,usage=use)),amount))
        print(json.dumps({'id':rid,'EUR':amount}))
