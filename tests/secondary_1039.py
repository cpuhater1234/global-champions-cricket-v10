"""v10.39 Phase 3B: secondary screens unification assertions + screenshots."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.39.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))
HTML = GAME.read_text(encoding='utf-8')
OUT = ROOT / 'docs/secondary-10.39'
OUT.mkdir(parents=True, exist_ok=True)

for needle in ['gcc1039-rank', 'gcc1039-top4', 'gcc1039-rules', 'gcc1039-empty',
               'Trade rules', 'ranked:!0', 'No recorded performances yet.']:
    assert needle in HTML, needle
assert 'String(u+1).padStart(2,"0")' not in HTML, 'draft leading zeros remain'


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        b = GAME.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(b)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'


def load(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(500)
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.wait_for_timeout(500)


def tab(page, name):
    page.evaluate("""()=>{const b=document.querySelector('[class*=_hudMenuToggle_]');
      const vis=[...document.querySelectorAll('button')].some(x=>x.offsetParent&&x.innerText.trim()==='STATS');
      if(b&&!vis)b.click();}""")
    page.wait_for_timeout(300)
    page.evaluate(
        """n=>{const b=[...document.querySelectorAll('button')]
          .find(x=>x.offsetParent&&x.innerText.trim().toLowerCase().includes(n));
          if(b)b.click();}""", name)
    page.wait_for_timeout(600)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    for w, h in [(1280, 900), (320, 700)]:
        page = b.new_page(viewport={'width': w, 'height': h})
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        load(page)
        for name, shot in [('stats', 'stats'), ('ladder', 'ladder'),
                           ('fixtures', 'fixtures')]:
            tab(page, name)
            if shot == 'stats':
                tab(page, 'league leaders')
            geo = page.evaluate("""()=>({sw:document.documentElement.scrollWidth,
              iw:innerWidth, ranks:document.querySelectorAll('.gcc1039-rank').length,
              top4:document.querySelectorAll('.gcc1039-top4').length})""")
            assert geo['sw'] <= geo['iw'], (w, shot, geo)
            if shot == 'stats':
                assert geo['ranks'] > 0, (w, 'no rank column', geo)
            if shot == 'ladder':
                assert geo['top4'] == 4, (w, 'top-four cut', geo)
            page.evaluate("()=>window.scrollTo(0,0)")
            page.screenshot(path=str(OUT / f'{shot}-{w}.jpg'), type='jpeg', quality=85)
        assert errs == [], (w, errs)
        page.close()
    # Draft board plain rounds + archive empty state via direct views if present.
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    load(page)
    tab(page, 'archive')
    page.screenshot(path=str(OUT / 'archive-1280.jpg'), type='jpeg', quality=85)
    assert errs == [], errs
    b.close()
print('secondary_1039 OK')
