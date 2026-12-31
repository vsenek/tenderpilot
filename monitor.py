"""Read-only probes. Run public checks separately from the private container."""
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPSConnection, HTTPConnection
from urllib.parse import urljoin, urlsplit
import json
import os
from pathlib import Path
import shutil
import ssl
import sys
import time

SITE = 'https://tenderpilot-agency-radar.courteoushymn8.chatgpt.site/'
PAGES = 'https://vsenek.github.io/tenderpilot/public/'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def get(url):
    u = urlsplit(url)
    require(u.scheme == 'https' and u.hostname in ('vsenek.github.io',
            'tenderpilot-agency-radar.courteoushymn8.chatgpt.site') and not u.port, 'unexpected endpoint')
    c = HTTPSConnection(u.hostname, timeout=10)
    try:
        c.connect()
        remaining = ssl.cert_time_to_seconds(c.sock.getpeercert()['notAfter']) - time.time()
        require(remaining > 14*86400, 'TLS certificate expires within 14 days')
        c.request('GET', u.path + ('?' + u.query if u.query else ''))
        r = c.getresponse()
        require(r.status == 200, f'HTTP {r.status} at {u.path}')
        data = r.read(4000001)
        require(0 < len(data) <= 4000000, 'empty or oversized response')
        return data
    finally:
        c.close()


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'link'):
            self.refs.append(dict(attrs).get('src' if tag == 'script' else 'href') or '')


def page(url):
    html = get(url).decode()
    require('TenderPilot' in html and 'id="languages"' in html, 'missing TenderPilot interface')
    parser = Assets()
    parser.feed(html)
    for name in ('app.js','radar.js','styles.css'):
        refs = [urljoin(url, r) for r in parser.refs if urljoin(url, r).split('?')[0] == url + name]
        require(len(refs) == 1, 'missing asset ' + name)
        data = get(refs[0])
        require(len(data.strip()) > 100 and not data.lstrip().startswith(b'<'), 'invalid asset ' + name)


def validate_feed(data, now):
    stamp = datetime.fromisoformat(data['at'].replace('Z','+00:00'))
    age = (now - stamp).total_seconds()
    require(-300 <= age <= 1800, 'feed timestamp outside freshness window')
    rows = data['rows']
    require(isinstance(rows,list) and all(isinstance(r,dict) and r.get('id') for r in rows),
            'invalid feed rows')
    return len(rows)


def radar():
    result = json.loads(get(SITE + 'api/tenders'))
    n = validate_feed(result, datetime.now(timezone.utc))
    print('Radar rows:',n)
    if n == 0:
        from feed import get_feed
        count = len(get_feed()['rows'])
        print('Direct TED rows:', count)
        require(count == 0, 'empty radar while direct TED search has results')
        print('::warning::Both searches returned zero rows')


def storage(path, marker, now):
    disk = shutil.disk_usage(path)
    require(disk.used / disk.total < .8, 'data disk at least 80% full')
    if marker:
        require(Path(marker).is_file() and 0 <= now-Path(marker).stat().st_mtime <= 26*3600,
                'verified backup missing or older than 26 hours')


def private():
    c = HTTPConnection('127.0.0.1',8080,timeout=5)
    try:
        c.request('GET','/healthz')
        r = c.getresponse()
        require(r.status == 200 and json.loads(r.read(1024)).get('ok') is True, 'healthz failed')
    finally:
        c.close()
    storage('/data', os.getenv('PILOT_BACKUP_MARKER'), time.time())


def public():
    failed = []
    for name, check in [('Pages',lambda:page(PAGES)),('Hosted',lambda:page(SITE)),('Radar',radar)]:
        for attempt in range(3):
            try:
                check()
                print(name,'OK')
                break
            except Exception as exc:
                if attempt < 2:
                    time.sleep(3)
                    continue
                failed.append(name)
                detail = str(exc) if type(exc) is ValueError else type(exc).__name__
                print('::error::',name,detail[:140])
    return int(bool(failed))


if __name__ == '__main__':
    if sys.argv[1:] == ['private']:
        private()
    elif sys.argv[1:] == ['public']:
        sys.exit(public())
    else:
        sys.exit('Use public or private')
