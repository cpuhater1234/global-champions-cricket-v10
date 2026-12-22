"""Rain-shortened overs copy regression; pass a build path for the negative control."""
import http.server
import json
import os
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
target = (root / (sys.argv[1] if len(sys.argv) > 1 else 'releases/playable/GCC-Unified-10.24.html')).resolve()

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(target.read_bytes())

server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1280, 'height': 900})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('console', lambda message: print('CONSOLE:', message.text) if message.type == 'error' else None)
        page.goto(f'http://127.0.0.1:{server.server_port}/', wait_until='domcontentloaded')
        fixture = json.loads((root / 'tests/fixtures/sav.json').read_text())
        page.evaluate('values => {localStorage.clear(); for (const [key,value] of Object.entries(values)) if(key !== "gcc-active-tab") localStorage.setItem(key,value)}', fixture)
        page.reload(wait_until='domcontentloaded')
        page.get_by_role('button', name='Continue career', exact=True).click()
        page.wait_for_function('() => GCC8.ui.view === "season"')

        # Move to the final league fixture (NOT v SIX) and force a rain-shortened allocation.
        info = page.evaluate('''() => {
            GCC.state.round = 13;
            GCC.state.weatherSeed = 102;
            GCC8.render(true);
            const fx = GCC.nextUserFixture();
            const weather = GCC.matchWeather(fx.home, fx.round, GCC.state.year);
            return {
                round: fx.round,
                ground: fx.home.ground,
                overs: GCC8_LIVE_RAIN.allocationFor(102, GCC.state.year, fx.round, fx.home, fx.away, weather),
                washout: GCC8_WASHOUT.scheduled(102, GCC.state.year, fx, weather),
            };
        }''')
        assert info['round'] == 14 and info['overs'] < 20 and not info['washout'], info
        expected = f"Reduced to {info['overs']} overs"
        print(f"PASS forced shortened fixture: {info['ground']} ({info['overs']} overs)")

        page.evaluate("() => GCC8.dispatch('prepare')")
        dialog = page.get_by_role('dialog')
        preview = dialog.inner_text()
        assert '[object Object]' not in preview, preview
        assert expected in preview, preview
        print('PASS match preview:', expected)

        page.get_by_role('button', name='Go to Toss & Play', exact=True).click()
        page.wait_for_timeout(400)
        bat_first = page.get_by_role('button', name='Bat First', exact=True)
        if bat_first.count() > 0 and bat_first.first.is_visible():
            toss_dialog = page.get_by_role('dialog').inner_text()
            assert '[object Object]' not in toss_dialog, toss_dialog
            bat_first.first.click()
            page.wait_for_timeout(500)

        page.wait_for_function('() => GCC8.ui.view === "matchReveal" && GCC8.ui.match && GCC8.ui.match.preMatch')
        toss_screen = page.locator('body').inner_text()
        assert '[object Object]' not in toss_screen, toss_screen
        assert expected in toss_screen, toss_screen
        assert info['ground'] in toss_screen, toss_screen
        print('PASS toss screen:', expected)
        assert not errors, errors
        browser.close()
finally:
    server.shutdown()
