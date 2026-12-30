from pathlib import Path
import sys
root = Path(__file__).parent / "public"
html = (root / "index.html").read_text()
html = html.replace('<link rel="stylesheet" href="styles.css">', '<style>' + (root / "styles.css").read_text() + '</style>')
html = html.replace('<script defer src="app.js"></script>', '')
html = html.replace('</body>', '<script>' + (root / "app.js").read_text() + '</script></body>')
case = (root / "case.html").read_text().split("</style>")[1].split("<a href=")[0]
html = html.replace('<a href="case.html">Read the product case</a>', '<details><summary>Read the product case</summary>'+case+'</details>')
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
(out / "TenderPilot.html").write_text(html)
(out / "TenderPilot-case.html").write_text((root / "case.html").read_text().replace('href="index.html"', 'href="TenderPilot.html"'))
