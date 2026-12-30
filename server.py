"""TenderPilot WSGI application. Run locally with python3 server.py."""
import base64
import hashlib
import io
import json
import mimetypes
import os
import secrets
import sqlite3
import zipfile
from contextlib import closing
from http.cookies import SimpleCookie
from pathlib import Path
from xml.etree import ElementTree
from wsgiref.simple_server import make_server

from engine import analyze

ROOT = Path(__file__).resolve().parent
DATABASE = os.getenv("PILOT_DB", str(ROOT / "pilot.sqlite3"))
MAX_FILE = 4 * 1024 * 1024
MAX_TEXT = 80000


def extract(payload):
    if "text" in payload:
        return payload["text"]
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
            if b"<!DOCTYPE" in xml.upper():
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
        return "\n".join(page.extract_text() or "" for page in pdf.pages)
    raise ValueError("Choose TXT, DOCX or PDF.")


def api(path, method, owner, body):
    with closing(sqlite3.connect(DATABASE, timeout=10)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS reviews (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, result TEXT NOT NULL,
            useful INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        db.execute("CREATE INDEX IF NOT EXISTS by_owner ON reviews(owner,created)")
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
        try:
            text = extract(body)
        except (ValueError, UnicodeError) as error:
            raise ValueError("Check file format. " + str(error)[:120]) from error
        except Exception as error:
            raise ValueError("Cannot read document. Paste its text instead.") from error
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
            raise ValueError("Supply 1–80,000 readable characters. Scans require OCR.")
        result = analyze(text, {"use_ai": os.getenv("PILOT_AI") == "1"})
        result["id"] = secrets.token_hex(16)
        db.execute("INSERT INTO reviews(id,owner,result) VALUES(?,?,?)",
                   (result["id"], owner, json.dumps(result)))
        return result


def application(env, start_response):
    path = env["PATH_INFO"]
    method = env["REQUEST_METHOD"]
    headers = [("X-Content-Type-Options", "nosniff"), ("Cache-Control", "no-store")]
    status = "200 OK"
    mime = "application/json"
    try:
        if path.startswith("/api/"):
            cookies = SimpleCookie(env.get("HTTP_COOKIE", ""))
            token = cookies["pilot"].value if "pilot" in cookies else ""
            if len(token) != 64 or not all(c in "0123456789abcdef" for c in token):
                token = secrets.token_hex(32)
                secure = "; Secure" if env.get("wsgi.url_scheme") == "https" else ""
                headers.append(("Set-Cookie", f"pilot={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000{secure}"))
            body = {}
            if method == "POST":
                size = int(env.get("CONTENT_LENGTH") or "0")
                if not 0 < size <= 6000000 or env.get("CONTENT_TYPE","").split(";")[0] != "application/json":
                    raise ValueError("Use JSON up to 6 MB.")
                body = json.loads(env["wsgi.input"].read(size))
                if not isinstance(body, dict):
                    raise ValueError("Invalid input.")
            owner = hashlib.sha256(token.encode()).hexdigest()
            data = json.dumps(api(path, method, owner, body)).encode()
        elif path in ("/", "/index.html", "/styles.css", "/app.js", "/radar.js", "/review.html", "/evals.json", "/case.html"):
            file = ROOT / "public" / (path[1:] or "index.html")
            data = file.read_bytes()
            mime = mimetypes.guess_type(file.name)[0] or "text/plain"
        else:
            status, data = "404 Not Found", b'{"error":"Not found"}'
    except (ValueError, KeyError, TypeError) as error:
        status = "400 Bad Request"
        data = json.dumps({"error": str(error)[:180]}).encode()
    except Exception:
        status, data = "500 Internal Server Error", b'{"error":"Unable to complete review."}'
    headers.extend([("Content-Type", mime+"; charset=utf-8"), ("Content-Length", str(len(data)))])
    start_response(status, headers)
    return [data]


if __name__ == "__main__":
    with make_server("127.0.0.1", int(os.getenv("PORT", "8080")), application) as server:
        print("TenderPilot running at http://127.0.0.1:%s" % server.server_port, flush=True)
        server.serve_forever()
