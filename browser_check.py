"""Browser acceptance for the real radar UI, with deterministic public-style fixtures."""
import json
import io
import zipfile
from test_server import pdf
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
ROWS = [
    dict(id="101-2026", title="ECB legal translation", buyer="European Central Bank",
         country="Germany", day="2027-01-13T11:00:00.000Z", deadlineUnverified=False,
         pairs="EN-AR", words=80000, price=12000, note="Public notice test fixture."),
    dict(id="102-2026", title="Ambiguous lot test fixture", buyer="Example buyer",
         country="Germany", day="2027-01-13", deadlineUnverified=True, words=80000,
         price=12000, note="Test fixture without an exact cutoff."),
]
BEFORE = datetime(2027, 1, 13, 10, 59, tzinfo=timezone.utc)
AFTER = datetime(2027, 1, 13, 11, 1, tzinfo=timezone.utc)


class BrowserCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cls.url = f"http://127.0.0.1:{port}"
        cls.server = subprocess.Popen(
            [sys.executable, "server.py"], cwd=ROOT,
            env={**os.environ, "PORT": str(port), "PILOT_DB": str(Path(cls.temp.name) / "pilot.sqlite3"),
                 "PILOT_MODE":"local", "PILOT_TED":"0", "PILOT_AI": "0", "OPENAI_API_KEY": ""},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        cls.addClassCleanup(cls.temp.cleanup)
        cls.addClassCleanup(cls.server.wait, timeout=5)
        cls.addClassCleanup(cls.server.terminate)
        for _ in range(60):
            try:
                with urlopen(cls.url, timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Test server did not start")
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser = cls.pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def test_deadlines_language_and_layout(self):
        for width in (360, 390, 768, 1024, 1440):
            with self.subTest(width=width):
                context = self.browser.new_context(viewport={"width": width, "height": 900}, locale="en-US")
                try:
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    def layout():
                        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1)
                        self.assertFalse(page.evaluate("""[...document.querySelectorAll('button,.tabs a,summary,summary div')].some(
                            e=>e.clientWidth && e.scrollWidth>e.clientWidth+1)"""))
                    page.clock.set_fixed_time(BEFORE)
                    page.route("**/api/tenders", lambda r: r.fulfill(
                        status=200, content_type="application/json",
                        body=json.dumps({"rows": ROWS, "at": BEFORE.isoformat()})))
                    page.goto(self.url + "/#radar")
                    page.locator('[data-status="all"]').click()
                    ecb = page.locator('[data-notice="101-2026"]')
                    unknown = page.locator('[data-notice="102-2026"]')
                    expect(ecb).to_be_visible()
                    page.check("#today")
                    page.check("#exact")
                    expect(page.locator("#found")).to_have_text("1")
                    expect(ecb).to_be_visible()
                    page.fill("#search","Ambiguous")
                    expect(page.locator("#found")).to_have_text("0")
                    page.click("#clear")
                    expect(page.locator("#found")).to_have_text("2")
                    expect(page.locator("#today")).not_to_be_checked()
                    expect(page.locator("#exact")).not_to_be_checked()
                    expect(ecb.locator("em")).to_have_text("Meets target")
                    expect(ecb).to_contain_text("2027-01-13" " 11:00:00 UTC")
                    expect(unknown.locator("em")).to_have_text("Deadline unverified")
                    expect(unknown).to_contain_text("Confirm exact lot deadline and time zone")
                    layout()
                    page.locator('[data-status="good"]').click()
                    expect(unknown).to_have_count(0)
                    page.locator('[data-status="all"]').click()
                    page.locator("#languages button[lang=ru]").click()
                    expect(unknown.locator("em")).to_have_text("Срок не подтверждён")
                    expect(unknown).to_contain_text("Сверьте точное время подачи по лоту и часовой пояс")
                    layout()
                    page.reload()
                    page.locator('[data-status="all"]').click()
                    expect(page.locator("html")).to_have_attribute("lang", "ru")
                    expect(unknown.locator("em")).to_have_text("Срок не подтверждён")
                    page.clock.set_fixed_time(AFTER)
                    page.locator("#search").fill("ECB")
                    expect(ecb.locator("em")).to_have_text("Исключены")
                    expect(ecb).to_contain_text("Срок подачи истёк")
                    layout()
                    page.locator("#languages button[lang=en]").click()
                    expect(ecb.locator("em")).to_have_text("Excluded")
                    expect(ecb).to_contain_text("Deadline passed")
                    page.locator('[data-status="eligible"]').click()
                    expect(ecb).to_have_count(0)
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1)
                    self.assertEqual(errors, [])
                finally:
                    context.close()


    def test_sample_calculator(self):
        for width in (360, 1440):
            with self.browser.new_context(viewport={"width":width,"height":900}) as context:
                page=context.new_page()
                page.goto(self.url+"/pilot.html")
                expect(page.locator("#minimum")).to_have_text("€2,600")
                page.locator("#volume").press("End")
                expect(page.locator("#reserve")).to_have_text("€8,750")
                expect(page.locator("#minimum")).to_have_text("€11,666.67")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),width+1)

    def test_import_history_and_pinning(self):
        docx = io.BytesIO()
        with zipfile.ZipFile(docx, "w") as archive:
            archive.writestr("word/document.xml", '<w:document xmlns:w="urn:test"><w:p><w:r><w:t>Payment: 45 days</w:t></w:r></w:p></w:document>')
        for ext, raw in [("txt", b"Payment: 45 days"), ("docx", docx.getvalue()), ("pdf", pdf())]:
            with self.subTest(ext=ext), self.browser.new_context(locale="en-US", viewport={"width":390,"height":850}) as ctx:
                p=ctx.new_page()
                p.goto(self.url + "/#review")
                expect(p.locator("#mode")).to_contain_text("Server connected")
                p.click("#new")
                p.set_input_files("#upload", {"name":"demo."+ext,"mimeType":"application/octet-stream","buffer":raw})
                with p.expect_response("**/api/analyze") as analysis:
                    p.click("#run")
                self.assertEqual(analysis.value.status,200)
                expect(p.locator("#collect")).to_have_value("45")
                for name,value in (("price","12000"),("words","80000"),("advance","30")):
                    p.fill("#"+name,value)
                expect(p.locator("#gap")).to_have_text("€3,700.00")
                p.click("#languages [lang=ru]")
                expect(p.locator("#advance")).to_have_value("30")
                p.click("#pin")
                expect(p.locator("#filter")).to_have_value("mine")
                expect(p.locator("#board details")).to_have_count(1)
                p.reload()
                expect(p.locator("#new")).to_be_enabled()
                p.select_option("#filter","mine")
                expect(p.locator("#board details")).to_have_count(1)
                p.click('.tabs [href="#review"]')
                p.click("#history")
                expect(p.locator("#storage")).to_contain_text("сохраните его в тендерах")
                p.locator("#items button").first.click()
                for key, value in (("price","12000"), ("words","80000"), ("advance","30"), ("collect","45")):
                    expect(p.locator("#"+key)).to_have_value(value)
                expect(p.locator("#gap")).to_have_text("€3,700.00")
                p.click("#history")
                p.once("dialog",lambda d:d.accept())
                with p.expect_response("**/api/delete") as deletion:
                    p.click(".deleteReview")
                self.assertEqual(deletion.value.json()["deleted"],1)
                expect(p.locator("#items")).to_have_text("Сохранённых разборов пока нет.")
                self.assertEqual(ctx.request.get(self.url+"/api/history").json(),[])


if __name__ == "__main__":
    unittest.main(verbosity=2)
