import json, os, sys, threading, http.server
from pathlib import Path
from playwright.sync_api import sync_playwright

target = Path(sys.argv[1] if len(sys.argv) > 1 else 'releases/playable/GCC-Unified-10.22.html')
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

    # 0. Structural check: toast is a polite live region
    page = b.new_page(viewport={'width': 320, 'height': 700})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url, wait_until='domcontentloaded')
    assert page.locator('#toast').get_attribute('role') == 'status', 'toast missing role=status'
    assert page.locator('#toast').get_attribute('aria-live') == 'polite', 'toast missing aria-live=polite'
    shown = "() => document.getElementById('toast').classList.contains('show')"
    page.evaluate("() => { GCC8_CLOCK.resume(); GCC.toast('first') }")
    page.wait_for_timeout(2000)
    assert page.evaluate(shown), 'toast hidden too early'
    page.evaluate("() => GCC.toast('second')")
    page.wait_for_timeout(2500)
    assert page.evaluate(shown), 'earlier timer hid newer toast'
    page.wait_for_function("() => !document.getElementById('toast').classList.contains('show')", timeout=3000)
    print('PASS toast: role=status aria-live=polite')
    page.close()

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
        assert page.get_by_role('alert').filter(has_text='could not be read').count() == 1, f'{label}: error not exposed as an alert'
        assert banner.count() == 1, f'{label}: expected 1 banner, got {banner.count()}'
        assert 'could not be read' in banner.inner_text(), f'{label}: unexpected text'
        box = banner.bounding_box()
        assert box and box['x'] >= 0 and (box['x'] + box['width']) <= 321, f'{label}: overflows 320px: {box}'
        close = banner.get_by_role('button', name='Dismiss message')
        size = close.bounding_box()
        assert size['width'] >= 44 and size['height'] >= 44, f'{label}: small target: {size}'
        for key in ('Enter', 'Space'):
            btn.focus()
            page.keyboard.press('Enter')
            for _ in range(200):
                if close.evaluate('e => e === document.activeElement'):
                    break
                page.keyboard.press('Tab')
            assert close.evaluate('e => e === document.activeElement'), f'{label}: Tab never reached close'
            if label == 'truncated' and key == 'Enter':
                page.wait_for_timeout(9500)
                assert banner.count() == 1, 'focused banner timed out'
            page.keyboard.press(key)
            assert banner.count() == 0, f'{label}: {key} did not dismiss'
            assert btn.evaluate('e => e === document.activeElement'), f'{label}: focus not returned'
        print(f'PASS corrupt ({label}): visible, single, fits 320px, keyboard dismiss')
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

    # 3. Corrupt localStorage + valid IndexedDB checkpoint: recovers without a banner
    page = b.new_page(viewport={'width': 320, 'height': 700})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url, wait_until='domcontentloaded')
    raw = json.loads(Path('tests/fixtures/sav.json').read_text(encoding='utf-8'))['gcc-save-v10']
    page.evaluate("""raw => new Promise((resolve, reject) => {
      const req = indexedDB.open('gcc-career-recovery-v1', 1);
      req.onupgradeneeded = () => {
        if (!req.result.objectStoreNames.contains('checkpoints')) req.result.createObjectStore('checkpoints');
      };
      req.onerror = () => reject(req.error);
      req.onsuccess = () => {
        const tx = req.result.transaction('checkpoints', 'readwrite');
        tx.objectStore('checkpoints').put({version: 1, cleared: false, raw, previous: null,
          updatedAt: Date.now(), strict: false}, 'career');
        tx.onabort = () => reject(tx.error);
        tx.oncomplete = () => { req.result.close(); resolve(true); };
      };
    })""", raw)
    page.evaluate("v => { localStorage.clear(); localStorage.setItem('gcc-save-v10', v); }", '{"v":10')
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career').first.click(timeout=10000)
    page.wait_for_function("() => window.GCC8?.ui?.view === 'season'", timeout=5000)
    assert page.locator('#gccLoadError').count() == 0, 'checkpoint recovery showed banner'
    print('PASS checkpoint recovery: no banner, season view')
    page.close()

    assert not errors, f'Page errors: {errors}'
    b.close()
