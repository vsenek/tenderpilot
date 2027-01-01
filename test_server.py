"""Synthetic documents and WSGI checks. No external requests."""
import base64
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import maintenance
import server
from qa.parser_fixture import parser


def pdf(count=1, encrypted=False):
    writer = PdfWriter()
    page = writer.add_blank_page(width=400, height=400)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 14 Tf 10 200 Td (Payment: 45 days) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    for _ in range(count - 1):
        writer.add_blank_page(width=400, height=400)
    if encrypted:
        writer.encrypt("sample")
    result = io.BytesIO()
    writer.write(result)
    return result.getvalue()


def encoded(data):
    return base64.b64encode(data).decode()


class Controls(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(server, "DATABASE", str(self.root / "source.db")))
        self.enterContext(patch.dict(os.environ, {"PILOT_MODE": "pilot", "OPENAI_API_KEY": "test",
            "PILOT_USERS": json.dumps({"a": "x"*32, "b": "y"*32})}, clear=True))

    def call(self, path, body=None, user="a", status=200, **extra):
        raw = json.dumps(body).encode()
        env = dict(PATH_INFO=path, REQUEST_METHOD="GET" if body is None else "POST",
                   CONTENT_LENGTH=str(len(raw)), CONTENT_TYPE="application/json")
        if user:
            password = "y" if user == "b" else "x"
            env["HTTP_AUTHORIZATION"] = "Basic " + encoded((user + ":" + password*32).encode())
        env["wsgi.input"] = io.BytesIO(raw)
        env.update(extra)

        def start(code, headers):
            self.assertEqual(int(code[:3]), status)
            self.headers = dict(headers)
        return json.loads(b"".join(server.application(env, start)))

    @patch("engine._model_quotes")
    def test_imports(self, model):
        self.enterContext(patch.dict(os.environ, PILOT_PARSER_SOCKET=self.enterContext(parser())))
        self.call("/api/history")
        self.assertEqual(self.headers["X-Pilot-Parser"], "available")
        for name, data in [("notice.txt", b"Payment: 45 days"), ("notice.pdf", pdf())]:
            review = self.call("/api/analyze", {"filename": name, "base64": encoded(data)})
            self.assertEqual(review["fields"]["payment_days"]["value"], "45")
        model.assert_not_called()

    def test_parser_missing(self):
        self.call("/api/history")
        self.assertNotIn("X-Pilot-Parser", self.headers)
        for name in ("notice.pdf", "notice.docx"):
            self.call("/api/analyze", {"filename":name, "base64":encoded(pdf())}, status=400)
        self.assertEqual(self.call("/api/history"), [])
        self.call("/api/analyze", {"text":"Payment: 45 days"})

    def test_limits(self):
        self.enterContext(patch.dict(os.environ, PILOT_PARSER_SOCKET=self.enterContext(parser())))
        for name, data in [("large.txt", b"x"*(server.MAX_FILE+1)),
                           ("large.pdf", pdf(81)), ("locked.pdf", pdf(encrypted=True)),
                           ("bad.pdf", b"no"), ("bad.txt", b"\xff")]:
            self.call("/api/analyze", {"filename": name, "base64": encoded(data)}, status=400)
        self.call("/api/analyze", {}, status=400, CONTENT_LENGTH="6000001")
        self.assertEqual(self.call("/api/history"), [])

    def test_access(self):
        self.assertTrue(self.call("/healthz", user=None)["ok"])
        self.call("/", user=None, status=401)
        self.call("/api/history", user="unknown", status=401)
        self.call("/api/history", HTTP_AUTHORIZATION="Basic invalid", status=401)
        self.call("/api/delete", {"all": True}, HTTP_ORIGIN="https://other.invalid", status=403)
        os.environ["PILOT_USERS"] = "{}"
        self.call("/healthz", status=503)
        os.environ["PILOT_MODE"] = "local"
        self.call("/api/history", REMOTE_ADDR="192.0.2.1", status=403)
        self.call("/api/history", HTTP_HOST="outside.invalid", status=403)

    @patch("feed.get_feed")
    def test_feed_route(self, get_feed):
        get_feed.return_value = {"rows": []}
        self.call("/api/tenders", user=None, status=401)
        get_feed.assert_not_called()
        self.assertEqual(self.call("/api/tenders"), {"rows": []})
        get_feed.side_effect = OSError("offline")
        self.call("/api/tenders", status=503)

    def test_isolation(self):
        review = self.call("/api/analyze", {"text": "Payment: 45 days"})
        workspace = self.headers["X-Pilot-Workspace"]
        self.assertEqual(self.call("/api/history", user="b"), [])
        self.assertNotEqual(workspace, self.headers["X-Pilot-Workspace"])
        request = {"id": review["id"]}
        self.assertEqual(self.call("/api/delete", request, user="b")["deleted"], 0)
        self.call("/api/feedback", dict(request, useful=True), user="b", status=400)
        self.assertEqual(self.call("/api/history"), [review])
        self.assertEqual(self.call("/api/delete", request)["deleted"], 1)
        self.assertEqual(self.call("/api/history"), [])

    def test_recovery(self):
        self.call("/api/analyze", {"text": "Old notice"})
        with maintenance.database(server.DATABASE) as db:
            db.execute("UPDATE reviews SET created=datetime('now','-31 days')")
        review = self.call("/api/analyze", {"text": "New notice"})
        self.assertEqual(self.call("/api/history"), [review])
        snapshot = self.root / "copy.db"
        maintenance.copy_database(server.DATABASE, snapshot)
        self.assertEqual(self.call("/api/delete", {"all": True})["deleted"], 1)
        with self.assertRaises(FileExistsError):
            maintenance.copy_database(snapshot, server.DATABASE)
        server.DATABASE = str(self.root / "restored.db")
        maintenance.copy_database(snapshot, server.DATABASE)
        self.assertEqual(self.call("/api/history"), [review])
