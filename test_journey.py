"""Loopback HTTP test, temporary SQLite, no email or external network."""
import base64
import io
import json
import os
import secrets
import tempfile
import threading
import unittest
import zipfile
from http.client import HTTPConnection
from unittest.mock import patch
from wsgiref.simple_server import make_server, WSGIRequestHandler

import server
from test_server import pdf
from qa.parser_fixture import parser


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


class Journey(unittest.TestCase):
    def start(self):
        srv = make_server("127.0.0.1", 0, server.application, handler_class=Quiet)
        self.port = srv.server_port
        threading.Thread(target=srv.serve_forever, args=(.03,), daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv

    def request(self, path, user="", body=None, status=200, **headers):
        if user:
            pair = (user + ":" + self.users[user]).encode()
            headers["Authorization"] = "Basic " + base64.b64encode(pair).decode()
        headers["Content-Type"] = "application/json"
        c = HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            c.request("POST" if body is not None else "GET", path,
                      None if body is None else json.dumps(body), headers)
            r = c.getresponse()
            raw = r.read()
            self.assertEqual(r.status, status)
            self.assertEqual(r.getheader("Cache-Control"), "no-store")
            return raw if r.getheader("Content-Type").startswith("text/") else json.loads(raw)
        finally:
            c.close()

    def test_pilot(self):
        self.users = {k:secrets.token_urlsafe(32) for k in ("one","two")}
        with tempfile.TemporaryDirectory() as d, parser() as endpoint, patch.object(server, "DATABASE", d+"/db"), \
                patch.dict(os.environ, PILOT_MODE="pilot", PILOT_USERS=json.dumps(self.users),
                           PILOT_AI="0", PILOT_TED="0", PILOT_PARSER_SOCKET=endpoint):
            srv = self.start()
            self.assertTrue(self.request("/healthz")["ok"])
            self.request("/", status=401)
            self.assertIn(b"TenderPilot", self.request("/", "one"))
            self.request("/api/tenders","one",status=503)
            self.request("/api/analyze","one",{"text":"demo"},403,Origin="https://other.invalid")
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                z.writestr("word/document.xml", '<w:document xmlns:w="urn:test"><w:p><w:r><w:t>Payment: 45 days</w:t></w:r></w:p></w:document>')
            for ext, raw in [("txt", b"Payment: 45 days"), ("docx", data.getvalue()), ("pdf", pdf())]:
                row = self.request("/api/analyze","one",dict(filename="sample."+ext,
                                   base64=base64.b64encode(raw).decode()))
                self.assertIn("45", str(row["fields"]["payment_days"]["value"]))
            self.request("/api/feedback","one",dict(id=row["id"], useful=True))
            srv.shutdown()
            self.start()
            self.assertEqual(len(self.request("/api/history","one")),3)
            self.assertEqual(self.request("/api/history","two"),[])
            self.request("/api/feedback","two",dict(id=row["id"],useful=True),400)
            self.request("/api/analyze","two",dict(text="do not save"),409,**{"X-Pilot-Workspace":"0"*64})
            self.assertEqual(self.request("/api/history","two"),[])
            self.assertEqual(self.request("/api/delete","two",dict(id=row["id"]))["deleted"],0)
            self.assertEqual(self.request("/api/delete","one",dict(all=True))["deleted"],3)
            self.assertEqual(self.request("/api/history","one"),[])
