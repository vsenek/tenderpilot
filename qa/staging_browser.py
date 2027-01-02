"""Ephemeral two-tenant rehearsal. No external traffic or stored credentials."""
import json, os, secrets, sys, tempfile, threading
from pathlib import Path
from wsgiref.simple_server import make_server
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

# Replay requests in a fresh in-memory bucket. Only the operator reads the inbox.
INTAKE = """
import worker from './worker.mjs';
import {readFileSync} from 'node:fs';
import {randomUUID} from 'node:crypto';
const rows = new Map(), origin = 'https://fixture.invalid';
const env = {INBOX_KEY:randomUUID(), BUCKET:{
  async get(key){return rows.get(key)},
  async put(key,value,opts={}){
    if(opts.onlyIf && rows.has(key)) return null;
    const row={key,uploaded:new Date(),customMetadata:opts.customMetadata};
    rows.set(key,row);
    return row;
  },
  async list({prefix}){return {objects:[...rows.values()].filter(r=>r.key.startsWith(prefix))}}
}};
const run=(path,opts)=>worker.fetch(new Request(origin+'/api/'+path,opts),env);
let receipt;
for(const body of JSON.parse(readFileSync(0,'utf8'))){
  const res=await run('sample',{method:'POST',body,headers:{
    Origin:origin,'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body))
  }});
  if(!res.ok) throw Error('Rejected sample');
  receipt=await res.json();
}
const inbox=await run('inbox',{headers:{Authorization:'Bearer '+env.INBOX_KEY}});
const activity=await run('activity');
console.log(JSON.stringify({receipt,items:(await inbox.json()).items,at:(await activity.json()).at}));
"""


def check_receipt(page):
    import subprocess
    attempts = []
    def submit(route):
        req = route.request
        assert req.method == 'POST' and req.headers['content-type'] == 'application/json'
        attempts.append(req.post_data)
        result = json.loads(subprocess.check_output(
            ['node', '--input-type=module', '-e', INTAKE], cwd=Path(__file__).resolve().parents[1],
            input=json.dumps(attempts), text=True, timeout=5))
        item, = result['items']
        assert result['at'] and item['pair'] == 'EN-FR' and item['plan'] == 'Starter'
        assert item['id'] == result['receipt']['ref'] == json.loads(attempts[0])['ref']
        if len(attempts) == 1:
            route.abort('failed')
        else:
            route.fulfill(json=result['receipt'])
    page.route('**/api/sample', submit)
    page.select_option('select[name=pair]', 'EN-FR')
    page.select_option('select[name=plan]', 'Starter')
    page.click('form button')
    expect(page.locator('#result')).to_contain_text('No receipt confirmed')
    expect(page.locator('#reference')).to_be_hidden()
    page.click('form button')
    expect(page.locator('#reference')).to_be_visible()
    assert len(attempts) == 2 and attempts[0] == attempts[1]
    ref = json.loads(attempts[0])['ref']
    expect(page.locator('#referenceCode')).to_have_value(ref)
    # Capture the clipboard argument without changing the host clipboard.
    page.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async v=>{window.copied=v}}})")
    page.click('#copyReference')
    expect(page.locator('#copyStatus')).to_have_text('Reference copied.')
    assert page.evaluate('window.copied') == ref
    print('Sample retry, single Worker inbox record, activity and copy PASS', page.viewport_size['width'])


def exercise(browser, url, width, output):
    users = {u:secrets.token_urlsafe(34) for u in ('alpha','beta')}
    os.environ['PILOT_USERS'] = json.dumps(users)
    def context(user):
        c = browser.new_context(http_credentials=dict(username=user,password=users[user]),
            viewport=dict(width=width,height=920), locale='en-US', service_workers='block')
        c.route('**/*',lambda r: r.continue_() if r.request.url.startswith(url+'/') else r.abort())
        return c
    with context('alpha') as a, context('beta') as b:
        p = a.new_page()
        def layout(name):
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(name,width)
            p.screenshot(path=output/f'{width}-{name}.png',full_page=True)
        p.goto(url+'/pilot.html')
        layout('pilot')
        p.get_by_role('link',name='Free sample',exact=True).click()
        expect(p.locator('#request')).to_be_in_viewport()
        check_receipt(p)
        p.get_by_role('link',name='Open tender radar',exact=True).click()
        expect(p.locator('#radarView')).to_be_visible()
        expect(p.locator('#profile')).to_be_enabled()
        p.select_option('#filter','demo')
        expect(p.locator('#board details').first).to_be_visible()
        layout('radar')
        p.click('#languages [lang=ru]')
        expect(p.locator('#board')).not_to_contain_text(' profit')
        expect(p.locator('#board')).not_to_contain_text('% margin')
        layout('radar-ru')
        p.click('#languages [lang=en]')
        p.click('.tabs [href="#review"]')
        p.click('#new')
        p.set_input_files('#upload',dict(name='terms.txt',mimeType='text/plain',buffer=b'Payment: 45 days'))
        with p.expect_response('**/api/analyze') as event:
            p.click('#run')
        response=event.value
        assert response.status==200
        row=response.json()
        expect(p.locator('#collect')).to_have_value('45')
        p.click('#history')
        p.locator('#items button').first.click()
        expect(p.locator('#collect')).to_have_value('45')
        other=b.new_page()
        other.goto(url+'/#review')
        other.click('#history')
        expect(other.locator('#items')).to_contain_text('No saved reviews')
        assert b.request.get(url+'/api/history').json()==[]
        assert b.request.post(url+'/api/delete',data={'id':row['id']}).json()=={'deleted':0}
        assert b.request.post(url+'/api/delete',data={'all':True}).json()=={'deleted':0}
        stale={'X-Pilot-Workspace':response.headers['x-pilot-workspace']}
        assert b.request.post(url+'/api/delete',data={'all':True},headers=stale).status==409
        assert a.request.get(url+'/api/history').json()==[row]
        os.environ['PILOT_USERS']=json.dumps({'beta':users['beta']})
        assert a.request.get(url+'/api/history').status==401
        assert a.request.post(url+'/api/delete',data={'all':True}).status==401
        assert b.request.get(url+'/api/history').json()==[]
        print('Two tenants, TXT, history, delete, stale workspace, revocation PASS',width)

if __name__=='__main__':
    output=Path(sys.argv[1])
    output.mkdir(exist_ok=True)
    os.environ.update(PILOT_MODE='pilot',PILOT_AI='0',PILOT_TED='0')
    with tempfile.TemporaryDirectory() as tmp, make_server('127.0.0.1',0,server.application) as http, sync_playwright() as pw:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        browser=pw.chromium.launch()
        try:
            for width in (360,390,768,1024,1440):
                server.DATABASE=str(Path(tmp)/f'{width}.db')
                exercise(browser,f'http://127.0.0.1:{http.server_port}',width,output)
        finally:
            browser.close()
            http.shutdown()
