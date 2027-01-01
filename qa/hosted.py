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
    if path=='/api/sample':return req.fulfill(json={'ok':True,'ref':req.request.post_data_json['ref']})
    if path not in assets:return req.abort()
    mime='text/javascript' if path.endswith('js') else 'text/css' if path.endswith('css') else 'text/html'
    req.fulfill(body=assets[path],content_type=mime+'; charset=utf-8')
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(locale='en-US',viewport={'width':375,'height':810})
    page.route('**/*',route)
    page.goto(origin+'/pilot.html')
    page.get_by_role('button',name='Show my sample').click()
    expect(page.locator('#result')).to_contain_text('Recorded anonymous interest')
    expect(page.locator('#referenceCode')).to_be_visible()
    reference=page.locator('#referenceCode').input_value()
    assert len(reference)==32 and all(ch in '0123456789abcdef' for ch in reference)
    assert page.locator('#referenceCode').get_attribute('readonly') is not None
    page.locator('#copyReference').click()
    expect(page.locator('#copyStatus')).to_contain_text('Reference')
    page.unroute('**/*',route)
    page.route('**/*',route)
    page.route('**/api/sample',lambda req:req.fulfill(json={'ok':True,'ref':'bad'}))
    page.get_by_role('button',name='Show my sample').click()
    expect(page.locator('#result')).to_contain_text('No receipt confirmed')
    expect(page.locator('#reference')).to_be_hidden()
    page.unroute('**/api/sample')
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
    page.click('#new')
    page.locator('#source').fill('Full-cutoff fixture\nLot: LOT-0001\nDeadline for receipt of tenders: 13/01/2099 11:00:00 (UTC+00:00)\nLot: LOT-0002\nDeadline for receipt of tenders: 13/01/2099 13:00:00 (UTC+02:00)')
    page.click('#run')
    expect(page.locator('#terms')).to_contain_text('2099-01-13T11:00:00.000Z')
    page.click('#pin')
    expect(page.locator('#board')).to_contain_text('Full-cutoff fixture')
    expect(page.locator('#board')).to_contain_text('11:00:00 UTC')
    browser.close()
