"""Real UI acceptance, entirely intercepted synthetic public responses."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect

ROOT = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'public'
ORIGIN = 'https://radar-fixture.chatgpt.site'
NOW = datetime(2027, 1, 13, 10, 0, tzinfo=timezone.utc)
ROW = dict(id='100-2027', title='Synthetic translation', buyer='Fixture', country='CY',
           day='2099-01-01T10:00:00Z', words=80000, price=12000,
           pairs='EN-AR', note='Synthetic public notice', url='https://ted.europa.eu/')
MIME = {'.html':'text/html', '.js':'text/javascript', '.css':'text/css'}

def snapshot(at, stale=False):
    return {'at':at.isoformat(), 'rows':[ROW], 'stale':stale}

def verify(browser, width):
    context=browser.new_context(locale='en-US', viewport={'width':width,'height':900})
    try:
        page=context.new_page()
        page.clock.install(time=NOW)
        errors=[]
        page.on('pageerror', lambda e:errors.append(str(e)))
        response={'body':snapshot(NOW+timedelta(minutes=6)), 'status':200}
        def handler(route):
            url=route.request.url
            if not url.startswith(ORIGIN+'/'):
                return route.abort()
            path=url[len(ORIGIN):].split('?')[0]
            if path=='/api/tenders':
                return route.fulfill(status=response['status'], json=response['body'])
            if path=='/api/history':
                return route.fulfill(json=[])
            if path not in ('/index.html','/app.js','/radar.js','/styles.css'):
                return route.abort()
            file=ROOT/path[1:]
            return route.fulfill(body=file.read_text(), content_type=MIME[file.suffix])
        page.route('**/*',handler)
        page.goto(ORIGIN+'/index.html#radar')
        page.wait_for_function('window.workspace !== undefined')
        expect(page.locator('#refresh')).to_be_enabled()
        page.select_option('#filter','all')
        # Baseline accepts this bad future timestamp as live; this assertion
        # deliberately comes before checking any new label.
        expect(page.locator('[data-notice="100-2027"]')).to_have_count(0)
        expect(page.locator('#feed')).to_contain_text('Cached TED · 1')
        expect(page.locator('#filter option[value=today]')).to_have_text('New today · 0')
        page.select_option('#filter','cached')
        expect(page.locator('[data-notice="100-2027"]')).to_be_visible()

        def refresh(body,status=200):
            response.update(body=body,status=status)
            page.click('#refresh')
            expect(page.locator('#refresh')).to_be_enabled()

        refresh(snapshot(NOW+timedelta(microseconds=123456)))
        expect(page.locator('#feed')).to_contain_text('TED live · 1')
        expect(page.locator('#filter option[value=today]')).to_have_text('New today · 1')
        page.select_option('#filter','today')
        expect(page.locator('[data-notice="100-2027"]')).to_be_visible()
        page.locator('#languages button[lang=ru]').click()
        expect(page.locator('#feed')).to_contain_text('Актуальные данные TED · 1')
        expect(page.locator('#filter option[value=today]')).to_have_text('Новые за сегодня · 1')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        refresh(snapshot(NOW, stale=True))
        expect(page.locator('#feed')).to_contain_text('Копия TED · 1')
        expect(page.locator('#filter option[value=today]')).to_have_text('Новые за сегодня · 0')
        expect(page.locator('[data-notice="100-2027"]')).to_have_count(0)
        page.select_option('#filter','cached')
        expect(page.locator('[data-notice="100-2027"]')).to_be_visible()

        page.locator('#languages button[lang=en]').click()
        refresh(snapshot(NOW-timedelta(minutes=14,seconds=50)))
        page.select_option('#filter','today')
        expect(page.locator('[data-notice="100-2027"]')).to_be_visible()
        page.clock.fast_forward(31_000)
        expect(page.locator('#feed')).to_contain_text('Cached TED · 1')
        expect(page.locator('#filter option[value=today]')).to_have_text('New today · 0')
        expect(page.locator('[data-notice="100-2027"]')).to_have_count(0)

        refresh(snapshot(NOW))
        expect(page.locator('#feed')).to_contain_text('TED live · 1')
        expect(page.locator('[data-notice="100-2027"]')).to_be_visible()
        refresh({'at':'not a timestamp','rows':[ROW]})
        expect(page.locator('#feed')).to_contain_text('TED unavailable · Cached TED · 1')
        expect(page.locator('#filter option[value=today]')).to_have_text('New today · 0')
        expect(page.locator('[data-notice="100-2027"]')).to_have_count(0)
        refresh({'error':'fixture unavailable'},503)
        expect(page.locator('#feed')).to_contain_text('TED unavailable')
        page.select_option('#filter','cached')
        expect(page.locator('[data-notice="100-2027"]')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        assert not errors, errors
        print(f'Radar freshness browser PASS ({width}px, EN/RU)')
    finally:
        context.close()

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    try:
        for width in (390,1440):
            verify(browser,width)
    finally:
        browser.close()
