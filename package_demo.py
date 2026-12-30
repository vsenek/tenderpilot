from pathlib import Path
import sys
import re
root = Path(__file__).parent / "public"
html = (root / "index.html").read_text()
html = re.sub(r'([?]v=[0-9a-f]+)(?=")', '', html)
html = html.replace('<link rel="stylesheet" href="styles.css">', '<style>' + (root / "styles.css").read_text() + '</style>')
scripts = ('app.js', 'radar.js')
for script in scripts:
    html = html.replace(f'<script defer src="{script}"></script>', '')
bundle = ''.join('<script>' + (root / script).read_text() + '</script>' for script in scripts)
html = html.replace('</body>', bundle + '</body>')
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
(out / 'TenderPilot.html').write_text(html)
