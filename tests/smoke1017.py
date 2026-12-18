import http.server
import os
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "releases" / "playable" / "GCC-Unified-10.17.html"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "sav.json"


class _ReleaseHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        payload = HTML_PATH.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class Smoke1017Test(unittest.TestCase):
    def test_release_opens_scorecard_and_enters_finals(self):
        self.assertTrue(HTML_PATH.exists(), f"Missing {HTML_PATH}")
        self.assertTrue(FIXTURE_PATH.exists(), f"Missing {FIXTURE_PATH}")

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _ReleaseHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=os.environ.get("CHROMIUM"),
                    args=["--no-sandbox", "--disable-dev-shm-usage"],
                )
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                page.evaluate(
                    "fixture => { localStorage.clear(); "
                    "for (const [key, value] of Object.entries(JSON.parse(fixture))) "
                    "if (key !== 'gcc-active-tab') localStorage.setItem(key, value); }",
                    FIXTURE_PATH.read_text(encoding="utf-8"),
                )
                page.reload()
                page.get_by_role("button", name="Continue career").click()
                page.wait_for_timeout(350)

                # Finding 9: the shipped release must open a real scorecard.
                page.evaluate("GCC.openScorecard(14)")
                page.locator(".scorecard-shell").wait_for(state="attached")
                self.assertIn("SCORECARD", page.locator(".scorecard-shell").inner_text())
                page.evaluate("GCC.closeModal()")

                # The same loaded career must enter the live Finals screen.
                self.assertTrue(page.evaluate("GCC8.dispatch('postSeason')"))
                page.wait_for_timeout(350)
                self.assertEqual(page.evaluate("GCC8.ui.view"), "finals")
                self.assertEqual(page.evaluate("GCC.state.finals.stage"), "ready")
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    unittest.main()
