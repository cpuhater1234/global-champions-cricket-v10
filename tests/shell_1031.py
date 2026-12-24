from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.31.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(GAME.read_bytes())


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'


def seed(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
        json.loads(SAVE),
    )
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")


def enter(page):
    page.evaluate("()=>GCC8.dispatch('editXI')")
    page.wait_for_selector('#gcc-playing-xi')
    page.wait_for_timeout(400)


FOCUS = """()=>{
  const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
  const a = sh?.activeElement || null;
  const d = document.activeElement || null;
  return {
    docTag: d?.tagName || null,
    docId: d?.id || null,
    shadowKey: a?.dataset?.focusKey || null,
    shadowTag: a?.tagName || null,
  };
}"""


HEAD = """()=>{const h=document.querySelector('header');return {
  club:h.style.getPropertyValue('--club').trim().toLowerCase(),
  stripe:getComputedStyle(h).borderTopColor,
  crest:h.textContent+'|'+h.innerHTML.includes('crest-'),
  want:GCC8.ui&&JSON.parse(localStorage.getItem('gcc-save-v10')).state.userClub.c.toLowerCase(),
  overflow:document.documentElement.scrollWidth-innerWidth}}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    for width in (1280, 390, 320):
        page = b.new_page(viewport={'width': width, 'height': 900})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        seed(page)
        season = page.evaluate(HEAD)
        assert season['club'] == season['want'], season
        assert season['overflow'] <= 0, (width, season)
        assert '2008 · Sydney Sixers' not in page.inner_text('body')
        enter(page)
        xi = page.evaluate(HEAD)
        assert (xi['club'], xi['stripe']) == (season['club'], season['stripe']), (season, xi)
        assert xi['overflow'] <= 0, (width, xi)
        text = page.evaluate("()=>document.getElementById('gcc-playing-xi').shadowRoot.textContent")
        assert 'MATCH SHEET' in text and 'TEAM SHEET' not in text and 'DESK' not in text
        assert not errors, errors
        page.close()
    b.close()

srv.shutdown()
print('shell_1031 OK')
