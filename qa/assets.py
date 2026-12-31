from pathlib import Path
import hashlib,re,sys
p=Path('public/index.html')
html=p.read_text()
for f in ['app.js','radar.js','styles.css']:
    v=hashlib.sha256((p.parent/f).read_bytes()).hexdigest()[:10]
    html,n=re.subn(re.escape(f)+r'(?:\?v=[a-f0-9]+)?(?=")',f+'?v='+v,html)
    if n!=1: raise SystemExit('Missing or duplicated '+f)
if '--write' in sys.argv:p.write_text(html)
if p.read_text()!=html:raise SystemExit('Stale assets')
