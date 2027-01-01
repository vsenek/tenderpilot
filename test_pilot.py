import base64
import io
import hashlib
from pathlib import Path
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

    @patch.dict(os.environ, {"PILOT_AI":"1","OPENAI_API_KEY":"fake"})
    @patch("engine.urlopen")
    def test_consent_and_evidence(self, send):
        body = {"attachments":[{"text":"Payment: 45 days"},{"text":"Allocation: €5000"}],
                "profile":{"private":"margin","use_ai":True}}
        for flag in (None, False, "true", 1):
            self.call("analyze", dict(body, use_ai=flag))
        send.assert_not_called()
        quotes = dict.fromkeys(engine.LABELS)
        quotes.update(budget="Allocation: €5000", requirements="days\n\nAllocation")
        response = {"status":"completed","output":[{"content":[
            {"type":"output_text","text":json.dumps(quotes)}]}]}
        send.return_value = io.BytesIO(json.dumps(response).encode())
        review = self.call("analyze", dict(body, use_ai=True))
        request = json.loads(send.call_args.args[0].data)
        self.assertEqual(request["input"],"Payment: 45 days\n\nAllocation: €5000")
        self.assertFalse(request["store"])
        self.assertEqual(review["mode"],"hybrid")
        self.assertEqual(review["fields"]["budget"]["source"],"openai")
        self.assertEqual(review["fields"]["budget"]["documents"],[2])
        self.assertIsNone(review["fields"]["requirements"]["value"])
        self.assertEqual(self.call("history")[0],review)
        self.assertEqual(send.call_count,1)

    @patch.dict(os.environ, {"PILOT_AI":"0","OPENAI_API_KEY":"fake"})
    @patch("engine.urlopen")
    def test_operator_disabled(self, send):
        review = self.call("analyze", {"text":"Payment: 45 days","use_ai":True})
        self.assertEqual(review["mode"],"rules")
        send.assert_not_called()

    @patch.dict(os.environ, {"PILOT_MODE":"pilot", "PILOT_AI":"1", "PILOT_AI_USER":"owner",
                             "OPENAI_API_KEY":"ignored", "PILOT_USERS":json.dumps({"owner":"a"*32,"guest":"b"*32})})
    @patch("engine.urlopen")
    def test_private_secret(self, send):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "openai.key"
            with patch.object(engine, "SECRET_PATH", str(path)):
                owner = hashlib.sha256(b"tenant:owner").hexdigest()
                guest = hashlib.sha256(b"tenant:guest").hexdigest()
                self.assertFalse(server.ai_available(owner))
                secret = "synthetic-private-value-only"
                path.write_text(secret)
                path.chmod(0o644)
                self.assertFalse(server.ai_available(owner))
                path.chmod(0o400)
                self.assertTrue(server.ai_available(owner))
                self.assertFalse(server.ai_available(guest))
                body = {"text":"Budget: €3000", "use_ai":True, "owner":owner}
                server.api("/api/analyze", "POST", guest, body)
                send.assert_not_called()
                send.side_effect = TimeoutError(secret)
                result = server.api("/api/analyze", "POST", owner, body)
                request = send.call_args.args[0]
                self.assertEqual(request.get_header("Authorization"), "Bearer " + secret)
                self.assertNotIn(secret, json.dumps(result))
                self.assertNotIn(secret, json.dumps(server.api("/api/history", "GET", owner, {})))
                self.assertEqual(result["mode"], "rules")

    def test_expired(self):
        self.assertEqual(self.call("analyze", {"text":"Deadline: 2020-03-04"})["decision"], "No bid")

    @patch.dict(os.environ, {"OPENAI_API_KEY":"fake"})
    @patch("engine._model_quotes",return_value={"budget":"€5000"})
    def test_false_citation(self, model):
        r = engine.analyze("No amount specified", {"use_ai":True})
        self.assertIsNone(r["fields"]["budget"]["value"])
        self.assertTrue(any("unsupported" in risk for risk in r["risks"]))

    @patch.dict(os.environ, {"OPENAI_API_KEY":"fake"})
    @patch("engine._model_quotes",side_effect=TimeoutError)
    def test_timeout(self, model):
        r = engine.analyze("Payment: 45 days", {"use_ai":True})
        self.assertEqual(r["mode"],"rules")
        self.assertEqual(r["fields"]["payment_days"]["value"],"45")
