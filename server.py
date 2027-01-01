"""TenderPilot WSGI application. Run locally with python3 server.py."""
import time
from commercial import enrich
import base64
import hashlib
import io
import json
import mimetypes
import os
import secrets
import sqlite3
import re
import subprocess
import sys
from urllib.parse import urlsplit
from maintenance import database, purge, retention
import zipfile
from http.cookies import SimpleCookie
from pathlib import Path
from xml.etree import ElementTree
from wsgiref.simple_server import make_server

from engine import analyze, model_key

ROOT = Path(__file__).resolve().parent
DATABASE = os.getenv("PILOT_DB", str(ROOT / "pilot.sqlite3"))
MAX_FILE = 4 * 1024 * 1024
MAX_TEXT = 80000


def extract(payload):
    if "text" in payload:
        return payload["text"]
    if not isinstance(payload.get("filename"), str) or not isinstance(payload.get("base64"), str):
        raise ValueError("Choose TXT, DOCX or PDF.")
    # Parse complex files outside the worker with a hard timeout and no API credentials.
    if Path(payload["filename"]).suffix.lower() in (".pdf", ".docx"):
        if os.getenv("PILOT_MODE", "local") == "pilot":
            from parser_rpc import extract_remote
            return extract_remote(os.getenv("PILOT_PARSER_SOCKET", ""),
                                  {"filename": payload["filename"], "base64": payload["base64"]})
        proc = subprocess.run([sys.executable, str(ROOT / "server.py"), "--extract"],
                              input=json.dumps(payload).encode(), stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, env={}, timeout=12)
        if proc.returncode:
            raise ValueError("Check the file (4 MiB max). PDF requires readable text on every page, no password and up to 80 pages.")
        return proc.stdout.decode("utf-8")
    return read_file(payload)


def read_file(payload):
    data = base64.b64decode(payload["base64"], validate=True)
    if len(data) > MAX_FILE:
        raise ValueError("File exceeds 4 MB.")
    ext = Path(payload["filename"]).suffix.lower()
    if ext == ".txt":
        return data.decode("utf-8-sig")
    if ext == ".docx":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            part = archive.getinfo("word/document.xml")
            if part.file_size > 8 * MAX_FILE:
                raise ValueError("Document too large.")
            xml = archive.read(part)
            if b"<!DOCTYPE" in xml.upper() or b"\x00" in xml:
                raise ValueError("Unsupported XML.")
            root = ElementTree.fromstring(xml)
            return "\n".join(
                "".join(t.text or "" for t in p.findall(".//{*}t"))
                for p in root.findall(".//{*}p"))
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ValueError("Install pypdf on the server or paste the PDF text.")
        pdf = PdfReader(io.BytesIO(data))
        if pdf.is_encrypted or len(pdf.pages) > 80:
            raise ValueError("Use an unencrypted PDF with up to 80 pages.")
        pages = []
        for page in pdf.pages:
            content = page.extract_text() or ""
            if not content.strip():
                raise ValueError("Page missing readable text. Run OCR first.")
            pages.append(content)
            if sum(map(len, pages)) > MAX_TEXT:
                raise ValueError("Document too large.")
        return "\n".join(pages)
    raise ValueError("Choose TXT, DOCX or PDF.")


def api(path, method, owner, body):
    if path == "/api/tenders" and method == "GET":
        from feed import get_feed
        return get_feed()
    if path == "/api/analyze" and method == "POST":
        result = prepare(body, owner=owner)
    with database(DATABASE) as db:
        purge(db)
        if path == "/api/delete" and method == "POST":
            if body.get("all") is True and "id" not in body:
                count = db.execute("DELETE FROM reviews WHERE owner=?", (owner,)).rowcount
            elif isinstance(body.get("id"), str):
                count = db.execute("DELETE FROM reviews WHERE owner=? AND id=?", (owner, body["id"])).rowcount
            else:
                raise ValueError("Provide a review id or all=true.")
            return {"deleted": count}
        if path == "/api/history" and method == "GET":
            rows = db.execute("SELECT result FROM reviews WHERE owner=? ORDER BY rowid DESC LIMIT 25", (owner,))
            return [json.loads(row[0]) for row in rows]
        if method != "POST":
            raise ValueError("Use POST.")
        if path == "/api/feedback":
            if type(body["useful"]) is not bool:
                raise ValueError("Expected yes or no.")
            changed = db.execute("UPDATE reviews SET useful=? WHERE owner=? AND id=?",
                                 (body["useful"], owner, body["id"]))
            if not changed.rowcount:
                raise ValueError("Unknown review.")
            return {"saved": True}
        if path != "/api/analyze":
            raise ValueError("Unknown API.")
        db.execute("INSERT INTO reviews(id,owner,result) VALUES(?,?,?)",
                   (result["id"], owner, json.dumps(result)))
        return result


def ai_available(owner):
    if os.getenv("PILOT_AI") != "1":
        return False
    if os.getenv("PILOT_MODE", "local") != "local":
        user = os.getenv("PILOT_AI_USER", "")
        if not user or owner != hashlib.sha256(("tenant:" + user).encode()).hexdigest():
            return False
    return bool(model_key())


def prepare(body, *, owner=None):
    try:
        started=time.monotonic()
        files=body.get("attachments", [body])
        if not isinstance(files,list) or not 1<=len(files)<=6 or not all(isinstance(f,dict) for f in files):
            raise ValueError("Provide 1–6 documents.")
        parts=[extract(f) for f in files]
        if any(not isinstance(x,str) or not x.strip() for x in parts):raise ValueError("Empty document")
        text="\n\n".join(parts)
    except (ValueError, UnicodeError) as error:
        raise ValueError("Check file format. " + str(error)[:120]) from error
    except Exception as error:
        raise ValueError("Cannot read document. Paste its text instead.") from error
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        raise ValueError("Supply 1–80,000 readable characters. Scans require OCR.")
    if "\x00" in text:
        raise ValueError("Use readable text without NUL bytes.")
    text.encode("utf-8")
    requested = body.get("use_ai") is True
    enabled = requested and ai_available(owner)
    result = analyze(text, {"use_ai": enabled}, documents=parts)
    if requested and not enabled:
        result["risks"].append("AI extraction unavailable. Showing local matches only.")
    enrich(result,parts,time.monotonic()-started)
    result["id"] = secrets.token_hex(16)
    return result


def accounts():
    mode = os.getenv("PILOT_MODE", "local")
    retention()
    if mode == "local":
        return {}
    if mode != "pilot":
        raise RuntimeError("Unknown mode")
    try:
        users = json.loads(os.getenv("PILOT_USERS", "{}"))
        if not isinstance(users, dict) or not users or not all(
                re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", name)
                and isinstance(secret, str) and re.fullmatch(r"[!-~]{32,256}", secret)
                for name, secret in users.items()) or len(set(users.values())) != len(users):
            raise RuntimeError("Invalid pilot credentials")
        return users
    except ValueError as exc:
        raise RuntimeError("Invalid pilot credentials") from exc


def authenticate(env, users):
    try:
        scheme, token = env.get("HTTP_AUTHORIZATION", "").split()
        username, password = base64.b64decode(token, validate=True).decode("ascii").split(":", 1)
        if scheme.lower() == "basic" and secrets.compare_digest(users.get(username, " " * 32), password):
            if username in users:
                return hashlib.sha256(("tenant:" + username).encode()).hexdigest()
    except ValueError:
        pass
    return None


def local_owner(env, headers):
    cookies = SimpleCookie(env.get("HTTP_COOKIE", ""))
    token = cookies["pilot"].value if "pilot" in cookies else ""
    if not re.fullmatch("[0-9a-f]{64}", token):
        token = secrets.token_hex(32)
        secure = "; Secure" if env.get("wsgi.url_scheme") == "https" else ""
        headers.append(("Set-Cookie", f"pilot={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000{secure}"))
    return hashlib.sha256(token.encode()).hexdigest()


def application(env, start_response):
    path = env["PATH_INFO"]
    method = env["REQUEST_METHOD"]
    headers = [("X-Content-Type-Options", "nosniff"), ("Cache-Control", "no-store"),
               ("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"),
               ("Referrer-Policy", "no-referrer")]
    status = "200 OK"
    mime = "application/json"
    try:
        users = accounts()
        owner = authenticate(env, users) if users else None
        host = env.get("HTTP_HOST", "localhost").lower()
        origin = env.get("HTTP_ORIGIN")
        if path == "/healthz" and method == "GET":
            with database(DATABASE) as db:
                db.execute("SELECT id FROM reviews LIMIT 1")
            data = b'{"ok":true}'
        elif not users and (env.get("REMOTE_ADDR", "127.0.0.1") not in ("127.0.0.1", "::1")
                            or not re.fullmatch(r"(localhost|127\.0\.0\.1|\[::1\])(:[0-9]+)?", host)):
            status, data = "403 Forbidden", b'{"error":"Local access only."}'
        elif users and not owner:
            headers.append(("WWW-Authenticate", 'Basic realm="TenderPilot"'))
            status, data = "401 Unauthorized", b'{"error":"Sign in."}'
        elif users and env.get("HTTP_X_PILOT_WORKSPACE") and env["HTTP_X_PILOT_WORKSPACE"] != owner:
            status, data = "409 Conflict", b'{"error":"Account changed. Reload."}'
        elif method == "POST" and (env.get("HTTP_SEC_FETCH_SITE", "same-origin") != "same-origin"
                                  or (origin and urlsplit(origin).netloc.lower() != host)):
            status, data = "403 Forbidden", b'{"error":"Invalid origin."}'
        elif path.startswith("/api/"):
            if not owner:
                owner = local_owner(env, headers)
            headers.append(("X-Pilot-Workspace", owner))
            if path == "/api/history" and method == "GET":
                if ai_available(owner):
                    headers.append(("X-Pilot-AI", "openai"))
                if not users or (os.getenv("PILOT_PARSER_SOCKET") and Path(os.environ["PILOT_PARSER_SOCKET"]).is_socket()):
                    headers.append(("X-Pilot-Parser", "available"))
            body = {}
            if method == "POST":
                size = int(env.get("CONTENT_LENGTH") or "0")
                if not 0 < size <= 6000000 or env.get("CONTENT_TYPE", "").split(";")[0] != "application/json":
                    raise ValueError("Use JSON up to 6 MB.")
                body = json.loads(env["wsgi.input"].read(size))
                if not isinstance(body, dict):
                    raise ValueError("Invalid input.")
            data = json.dumps(api(path, method, owner, body)).encode()
        elif method == "GET" and path in ("/", "/index.html", "/styles.css", "/app.js", "/radar.js", "/review.html", "/evals.json", "/case.html", "/pilot.html", "/legal.html", "/pilot.css", "/pilot.js"):
            file = ROOT / "public" / (path[1:] or "index.html")
            data = file.read_bytes()
            mime = mimetypes.guess_type(file.name)[0] or "text/plain"
        else:
            status, data = "404 Not Found", b'{"error":"Not found"}'
    except (ValueError, KeyError, TypeError) as error:
        status = "400 Bad Request"
        data = json.dumps({"error": str(error)[:180]}).encode()
    except (RuntimeError, OSError, sqlite3.Error):
        status, data = "503 Service Unavailable", b'{"error":"Service unavailable."}'
    except Exception:
        status, data = "500 Internal Server Error", b'{"error":"Unable to complete review."}'
    headers.extend([("Content-Type", mime+"; charset=utf-8"), ("Content-Length", str(len(data)))])
    start_response(status, headers)
    return [data]


if __name__ == "__main__":
    if sys.argv[1:] == ["--extract"]:
        if sys.platform.startswith("linux"):
            import resource
            resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
            resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
        sys.stdout.buffer.write(read_file(json.load(sys.stdin.buffer)).encode("utf-8"))
        sys.exit()
    with make_server("127.0.0.1", int(os.getenv("PORT", "8080")), application) as server:
        print("TenderPilot running at http://127.0.0.1:%s" % server.server_port, flush=True)
        server.serve_forever()
