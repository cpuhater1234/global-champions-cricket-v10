import os, sys, threading, http.server
from pathlib import Path
from playwright.sync_api import sync_playwright

target = Path(sys.argv[1] if len(sys.argv) > 1 else 'releases/playable/GCC-Unified-10.19.html')
assert target.exists(), f'Missing {target}'

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        if self.path != '/':
            self.send_error(404); return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(target.read_bytes())

server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = 'http' + '://' + '127.0.0.1:' + str(server.server_port)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    errors = []

    # 1. Corrupt saves (truncated, malformed, empty) + double-click guard + 320px fit
    for label, payload in [('truncated', '{"v":10'), ('garbage', '{not json'), ('empty', '{}')]:
        page = b.new_page(viewport={'width': 320, 'height': 700})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(url, wait_until='domcontentloaded')
        page.evaluate("v => { localStorage.clear(); localStorage.setItem('gcc-save-v10', v); }", payload)
        page.reload(wait_until='domcontentloaded')
        btn = page.get_by_role('button', name='Continue career').first
        btn.click(timeout=10000)
        btn.click(timeout=10000)
        banner = page.locator('#gccLoadError')
        try:
            banner.wait_for(state='visible', timeout=3000)
        except Exception:
            page.close()
            raise AssertionError(f'{label}: #gccLoadError did not appear (fix not present)')
        assert banner.count() == 1, f'{label}: expected 1 banner, got {banner.count()}'
        assert 'could not be read' in banner.inner_text(), f'{label}: unexpected text'
        box = banner.bounding_box()
        assert box and box['x'] >= 0 and (box['x'] + box['width']) <= 321, f'{label}: overflows 320px: {box}'
        print(f'PASS corrupt ({label}): visible, single, fits 320px')
        page.close()

    # 2. Valid save negative case (no banner)
    page = b.new_page(viewport={'width': 320, 'height': 700})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url, wait_until='domcontentloaded')
    sav = Path('tests/fixtures/sav.json').read_text()
    page.evaluate("x => { localStorage.clear(); for (const [k,v] of Object.entries(JSON.parse(x))) if (k !== 'gcc-active-tab') localStorage.setItem(k, v); }", sav)
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career').first.click(timeout=10000)
    page.wait_for_timeout(400)
    assert page.locator('#gccLoadError').count() == 0, 'valid save showed #gccLoadError'
    print('PASS valid save: no banner')
    page.close()

    assert not errors, f'Page errors: {errors}'
    b.close()
