import base64
import io
import json
import os
import tempfile
import unittest
import zipfile
from unittest.mock import patch
import engine
import server


class Pilot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        server.DATABASE = temp.name + "/test.db"
        self.cookie = ""
        os.environ["PILOT_AI"] = "0"

    def call(self, endpoint, payload=None, status=200):
        raw = json.dumps(payload).encode()
        env = {"PATH_INFO": "/api/" + endpoint, "REQUEST_METHOD": "POST" if payload else "GET",
               "CONTENT_LENGTH": str(len(raw)), "CONTENT_TYPE": "application/json",
               "HTTP_COOKIE": self.cookie, "wsgi.input": io.BytesIO(raw)}
        def start(code, headers):
            self.assertEqual(int(code[:3]), status)
            if "Set-Cookie" in dict(headers):
                self.cookie = dict(headers)["Set-Cookie"].split(";")[0]
        return json.loads(b"".join(server.application(env, start)))

    def test_scope_and_repeat_feedback(self):
        review = self.call("analyze", {"text": "Budget: €3000"})
        self.assertEqual(self.call("history"), [review])
        for useful in (True, False):
            vote = {"id": review["id"], "useful": useful}
            self.assertTrue(self.call("feedback", vote)["saved"])
        self.cookie = ""
        self.assertEqual(self.call("history"), [])
        self.call("feedback", vote, 400)

    def test_docx(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("word/document.xml", '<w:document xmlns:w="urn:test"><w:p><w:r><w:t>Бюджет: 5000 евро</w:t></w:r></w:p></w:document>')
        r = self.call("analyze", {"filename":"notice.docx","base64":base64.b64encode(buf.getvalue()).decode()})
        self.assertEqual(r["fields"]["budget"]["value"], "5000 евро")

    def test_invalid(self):
        for body in [{"text":""},{"text":"a"*80001},{"filename":"bad.docx","base64":"Zg=="}]:
            self.call("analyze", body, 400)

    def test_conflict(self):
        r = self.call("analyze", {"text":"Budget: €8000\nBudget: €9000"})
        self.assertIsNone(r["fields"]["budget"]["value"])

    def test_expired(self):
        self.assertEqual(self.call("analyze", {"text":"Deadline: 2020-03-04"})["decision"], "No bid")

    @patch.dict(os.environ, {"OPENAI_API_KEY":"fake"})
    @patch("engine._model_quotes",return_value={"budget":"€5000"})
    def test_false_citation(self, model):
        r = engine.analyze("No amount specified")
        self.assertIsNone(r["fields"]["budget"]["value"])
        self.assertTrue(any("unsupported" in risk for risk in r["risks"]))

    @patch.dict(os.environ, {"OPENAI_API_KEY":"fake"})
    @patch("engine._model_quotes",side_effect=TimeoutError)
    def test_timeout(self, model):
        r = engine.analyze("Payment: 45 days")
        self.assertEqual(r["mode"],"rules")
        self.assertEqual(r["fields"]["payment_days"]["value"],"45")
