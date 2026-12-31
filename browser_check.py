"""Browser acceptance for the real radar UI, with deterministic public-style fixtures."""
import json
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
    dict(id="824037-2026", title="ECB legal translation", buyer="European Central Bank",
         country="Germany", day="2027-01-13T11:00:00.000Z", deadlineUnverified=False,
         words=80000, price=12000, note="Public notice test fixture."),
    dict(id="824038-2026", title="Ambiguous lot test fixture", buyer="Example buyer",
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
                 "PILOT_AI": "0", "OPENAI_API_KEY": ""},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        cls.addClassCleanup(cls.temp.cleanup)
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
        for width in (390, 768, 1024, 1440):
            with self.subTest(width=width):
                context = self.browser.new_context(viewport={"width": width, "height": 900}, locale="en-US")
                try:
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.clock.set_fixed_time(BEFORE)
                    page.route("**/api/tenders", lambda r: r.fulfill(
                        status=200, content_type="application/json",
                        body=json.dumps({"rows": ROWS, "at": BEFORE.isoformat()})))
                    page.goto(self.url + "/#radar")
                    page.locator("#filter").select_option("all")
                    ecb = page.locator('[data-notice="824037-2026"]')
                    unknown = page.locator('[data-notice="824038-2026"]')
                    expect(ecb).to_be_visible()
                    expect(ecb.locator("em")).to_have_text("Meets target")
                    expect(ecb).to_contain_text("2027-01-13 11:00:00 UTC")
                    expect(unknown.locator("em")).to_have_text("Deadline unverified")
                    expect(unknown).to_contain_text("Confirm exact lot deadline and time zone")
                    page.locator("#filter").select_option("good")
                    expect(unknown).to_have_count(0)
                    page.locator("#filter").select_option("all")
                    page.locator("#languages button[lang=ru]").click()
                    expect(unknown.locator("em")).to_have_text("Срок не подтверждён")
                    expect(unknown).to_contain_text("Сверьте точное время подачи по лоту и часовой пояс")
                    page.reload()
                    page.locator("#filter").select_option("all")
                    expect(page.locator("html")).to_have_attribute("lang", "ru")
                    expect(unknown.locator("em")).to_have_text("Срок не подтверждён")
                    page.clock.set_fixed_time(AFTER)
                    page.locator("#search").fill("ECB")
                    expect(ecb.locator("em")).to_have_text("Исключены")
                    expect(ecb).to_contain_text("Срок подачи истёк")
                    page.locator("#languages button[lang=en]").click()
                    expect(ecb.locator("em")).to_have_text("Excluded")
                    expect(ecb).to_contain_text("Deadline passed")
                    page.locator("#filter").select_option("eligible")
                    expect(ecb).to_have_count(0)
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1)
                    self.assertEqual(errors, [])
                finally:
                    context.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
