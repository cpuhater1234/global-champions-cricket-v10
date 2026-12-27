"""v10.44 hub density: desktop panels fill both columns, no overflow.

Fixture save resumes on the Season Hub (regular season complete).
Asserts at 1280: summary spans the rail width, aside panels sit in
two columns below it, total rail height is materially under the
10.42 stacked-aside height (761px at this fixture), the aside
landmark survives, and 320/390/1280 have no horizontal overflow
or page errors.
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading
ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT/'releases/playable/GCC-Unified-10.44.html'
SAVE = json.loads((ROOT/'tests/fixtures/sav.json').read_text(encoding='utf-8'))
OUT = ROOT/'docs/hub-10.44'; OUT.mkdir(parents=True, exist_ok=True)
assert '_railAside_' in GAME.read_text(encoding='utf-8')

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        b = GAME.read_bytes()
        self.send_response(200); self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers(); self.wfile.write(b)

srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'

GEO = """()=>{
  const r=document.querySelector('[class*=_railLayout_]');
  if(!r) return null;
  const rb=r.getBoundingClientRect();
  const panels=[...r.querySelectorAll('section')].map(e=>{
    const x=e.getBoundingClientRect();
    return {x:Math.round(x.x),y:Math.round(x.y),w:Math.round(x.width),h:Math.round(x.height),
            title:(e.innerText||'').split('\\n')[0].slice(0,32)}});
  return {layoutH:Math.round(rb.height), layoutW:Math.round(rb.width),
          aside:!!r.querySelector('aside'), panels,
          overflow:document.documentElement.scrollWidth-innerWidth};
}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    for w, h in [(1280, 900), (390, 844), (320, 700)]:
        page = b.new_page(viewport={'width': w, 'height': h})
        errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(URL, wait_until='domcontentloaded')
        page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
        page.reload(wait_until='domcontentloaded')
        # Storage-ready + enabled Continue, bounded retry (PR #41 P2).
        page.wait_for_function(
            "()=>{const r=window.GCC8?.read;"
            "if(r?.storageReady && !r.storageReady())return false;"
            "const b=[...document.querySelectorAll('button')].find(x=>"
            "x.innerText.trim().toLowerCase().startsWith('continue career'));"
            "return !!b && !b.disabled}", timeout=15000)
        page.evaluate("()=>[...document.querySelectorAll('button')].find(x=>x.innerText.trim().toLowerCase().startsWith('continue career')).click()")
        page.wait_for_function("()=>GCC8.ui.view==='season'", timeout=15000)
        page.wait_for_timeout(400)
        geo = page.evaluate(GEO)
        assert geo and geo['overflow'] <= 0, (w, geo)
        assert geo['aside'], (w, 'aside landmark lost', geo)
        assert len(geo['panels']) >= 4, (w, geo)
        if w >= 1024:
            summary, rest = geo['panels'][0], geo['panels'][1:]
            assert summary['w'] >= geo['layoutW'] - 2, ('summary not full width', geo)
            xs = {p['x'] for p in rest}
            assert len(xs) >= 2, ('aside panels not in two columns', geo)
            assert all(p['y'] >= summary['y'] + summary['h'] - 2 for p in rest), geo
            # 10.42 stacked aside measured 761px on this fixture.
            assert geo['layoutH'] < 720, ('hub not denser', geo)
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=str(OUT/f'hub-{w}.jpg'), type='jpeg', quality=85)
        assert errs == [], (w, errs)
        page.close()
        print('hub_density', w, 'OK', geo['layoutH'])
    b.close()
print('hub_density_1044 OK')
