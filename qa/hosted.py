"""Offline hosted-worker UI test. All requests are fulfilled from the local build."""
import json, io, zipfile, sys
from pathlib import Path
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_server import pdf
assets,_=json.JSONDecoder().raw_decode(Path('dist/server/index.js').read_text().removeprefix('const assets='))
origin='https://fixture.chatgpt.site'
def route(req):
    url=req.request.url
    if not url.startswith(origin+'/'):return req.abort()
    path=url[len(origin):].split('?')[0]
    if path=='/api/tenders':
        return req.fulfill(json={'at':datetime.now(timezone.utc).isoformat(),'rows':[dict(id='100-2027',title='Translation',buyer='Fixture',country='CY',note='Public',url='https://ted.europa.eu/',day='2099-01-01T10:00:00Z')]})
    if path=='/api/sample':return req.fulfill(json={'ok':True})
    if path not in assets:return req.abort()
    mime='text/javascript' if path.endswith('js') else 'text/css' if path.endswith('css') else 'text/html'
    req.fulfill(body=assets[path],content_type=mime+'; charset=utf-8')
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(locale='en-US',viewport={'width':375,'height':810})
    page.route('**/*',route)
    page.goto(origin+'/pilot.html')
    page.locator('button').click()
    expect(page.locator('#result')).to_contain_text('Recorded')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.goto(origin+'/index.html#radar')
    expect(page.locator('#board details')).to_have_count(1)
    page.select_option('#filter','today')
    expect(page.locator('#board details')).to_have_count(1)
    page.locator('.tabs a[href="#review"]').click()
    page.locator('#new').click()
    doc=io.BytesIO()
    with zipfile.ZipFile(doc,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('word/document.xml','<w:document xmlns:w="urn:test"><w:p>English into Russian</w:p><w:p>Budget: EUR 4500</w:p><w:p>15000 words</w:p></w:document>')
    page.set_input_files('#upload',[dict(name='quote.docx',mimeType='application/octet-stream',buffer=doc.getvalue()),dict(name='annex.pdf',mimeType='application/pdf',buffer=pdf())])
    page.click('#run')
    expect(page.locator('#collect')).to_have_value('45',timeout=15000)
    expect(page.locator('#words')).to_have_value('15000')
    expect(page.locator('#price')).to_have_value('4500')
    expect(page.locator('#terms')).to_contain_text('EN-RU')
    browser.close()
