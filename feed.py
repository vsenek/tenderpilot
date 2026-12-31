"""Public TED metadata only. Browser input never influences the destination or query."""
from datetime import datetime, timezone, timedelta
from urllib.request import build_opener, HTTPRedirectHandler, Request
from threading import Lock
from time import monotonic
import re
import json
import os

URL = "https://api.ted.europa.eu/v3/notices/search"
DATE = "deadline-receipt-tender-date-lot"
TIME = "deadline-receipt-tender-time-lot"
FIELDS = ["publication-number","notice-title","buyer-name","buyer-country","identifier-lot",DATE,TIME]
_lock = Lock()
_cached = None
_valid_until = 0


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def label(value):
    if isinstance(value, dict):
        return label(value.get("eng") or value.get("en") or next(iter(value.values()), ""))
    if isinstance(value, list):
        return " · ".join(map(label, value))[:600]
    return value[:600] if isinstance(value,str) else ""


def values(value):
    if isinstance(value, str):
        return [value]
    return value if isinstance(value,list) and all(isinstance(s,str) for s in value) else []


def cutoff(n):
    dates, times, lots = (values(n.get(k)) for k in (DATE,TIME,"identifier-lot"))
    known = []
    for d in dates:
        if re.fullmatch(r"\d{4}-\d\d-\d\d(?:Z|[+-]\d\d:\d\d)?", d):
            try:
                known.append(datetime.strptime(d[:10],"%Y-%m-%d").date().isoformat())
            except ValueError:
                pass
    unresolved = dict(day=min(known,default=None),deadlineUnverified=True)
    if not (known and len(known)==len(dates)==len(times)==len(lots)==len(set(lots))
            and all(lots) and len(set(dates))==len(set(times))==1):
        return unresolved
    time = re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,3})?)?(Z|[+-](?:0\d|1[0-4]):[0-5]\d)", times[0])
    if not time or dates[0][10:] not in ("",time[1]):
        return unresolved
    try:
        stamp = datetime.fromisoformat((known[0]+'T'+times[0]).replace("Z","+00:00"))
        return dict(day=stamp.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z"),
                    deadlineUnverified=False)
    except (ValueError,OverflowError):
        return unresolved


def download(page, now, timeout):
    since=(now-timedelta(days=1)).strftime("%Y%m%d")
    query=f"(classification-cpv=79530000 OR classification-cpv=79540000) AND {DATE}>={since}"
    payload=dict(query=query,fields=FIELDS,scope="ACTIVE",limit=100,page=page)
    request=Request(URL,data=json.dumps(payload).encode(),
                    headers={"Content-Type":"application/json","Accept":"application/json"})
    with build_opener(NoRedirect).open(request,timeout=timeout) as response:
        raw=response.read(4_000_001)
        if len(raw)>4_000_000:
            raise OSError("TED response too large")
        body=json.loads(raw)
    if not isinstance(body,dict) or not isinstance(body.get('notices'),list):
        raise OSError("Invalid TED response")
    return body


def collect(now, reader=download):
    end=monotonic()+9
    rows={}
    for page in range(1,6):
        remaining=end-monotonic()
        if remaining<=0:
            raise OSError("TED timeout")
        body=reader(page,now,min(remaining,5))
        if body.get('timedOut'):
            raise OSError("TED partial response")
        for n in body["notices"]:
            if not isinstance(n,dict):
                raise OSError("Invalid TED notice")
            key=label(n.get("publication-number"))
            if not re.fullmatch(r"[0-9]+-[0-9]{4}",key):
                raise OSError("Missing TED ID")
            rows[key]=dict(id=key,title=label(n.get("notice-title")) or key,
                buyer=label(n.get("buyer-name")),country=label(n.get("buyer-country")),
                url="https://ted.europa.eu/en/notice/-/detail/"+key,
                note="TED metadata. Confirm lot, time zone, languages, volumes and eligibility in the original notice.",
                **cutoff(n))
        total=body.get("totalNoticeCount")
        if type(total) is int and len(rows)<total and len(body["notices"])<100:
            raise OSError("TED incomplete result set")
        if len(body["notices"])<100 or total==len(rows):
            break
    else:
        raise OSError("TED result set truncated")
    return dict(rows=list(rows.values()),at=now.isoformat().replace("+00:00","Z"))


def get_feed():
    global _cached,_valid_until
    if os.getenv("PILOT_TED","1")!="1":
        raise OSError("TED offline")
    with _lock:
        if monotonic()>=_valid_until:
            try:
                for attempt in range(2):
                    try:
                        _cached=collect(datetime.now(timezone.utc))
                        break
                    except (OSError,ValueError,RecursionError):
                        if attempt:raise
            except (OSError,ValueError,RecursionError) as exc:
                _valid_until=monotonic()+30
                if _cached and (datetime.now(timezone.utc)-datetime.fromisoformat(_cached['at'].replace('Z','+00:00'))).total_seconds()<86400:
                    _cached=dict(_cached,stale=True)
                    return _cached
                _cached=None
                raise OSError("TED unavailable") from exc
            _valid_until=monotonic()+900
        if _cached is None:
            raise OSError("TED unavailable")
        return _cached


if __name__=="__main__":
    result=get_feed()
    print(json.dumps({"at":result["at"],"rows":len(result["rows"]),
                      "exact":sum(not r["deadlineUnverified"] for r in result["rows"])}))
