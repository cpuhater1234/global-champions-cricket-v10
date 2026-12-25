"""v10.34 Playing XI rating colours: row OVR, XI Rating, In-form collision."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading
ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.34.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')
HTML = GAME.read_text(encoding='utf-8')
assert '--gcc-rating-elite-on-paper: #0e6b7d' in HTML
assert 'gxi-xi-rating' in HTML and 'data-rating-tier' in HTML

def lum(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)
# On-paper variants clear 4.5 on cream; dark tokens clear 4.5 on indigo.
for hexv in ['0e6b7d', '3f6b2f', '7a5c2e', '4a5d73']:
    rgb = tuple(int(hexv[i:i+2], 16) for i in (0, 2, 4))
    assert contrast(rgb, (0xF3, 0xEF, 0xE5)) >= 4.5, hexv
for hexv in ['3ec6e0', '8fbd73', 'c9b896', '9aadc2']:
    rgb = tuple(int(hexv[i:i+2], 16) for i in (0, 2, 4))
    assert contrast(rgb, (0x0F, 0x1C, 0x2E)) >= 4.5, hexv

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header('Content-Type', 'text/html;charset=utf-8'); self.end_headers()
        self.wfile.write(GAME.read_bytes())
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', json.loads(SAVE))
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.evaluate("()=>GCC8.dispatch('editXI')")
    page.wait_for_function("()=>document.getElementById('gcc-playing-xi')?.shadowRoot?.querySelector('.gxi-ovr')")
    out = page.evaluate("""()=>{
      const sh=document.getElementById('gcc-playing-xi').shadowRoot;
      const ovrs=[...sh.querySelectorAll('.gxi-row .gxi-ovr')].map(e=>({v:+e.textContent,tier:e.dataset.ratingTier,color:getComputedStyle(e).color}));
      const xi=sh.querySelector('.gxi-xi-rating');
      const form=sh.querySelector('.gxi-form-positive,.gxi-tag.gxi-tone-positive');
      return {ovrs, xi: xi?{v:+xi.textContent,tier:xi.dataset.ratingTier,color:getComputedStyle(xi).color}:null,
        form: form?{text:form.textContent.trim(),color:getComputedStyle(form).color}:null,
        bench:[...sh.querySelectorAll('.gxi-ovr-paper')].length};
    }""")
    assert out['ovrs'], out
    for o in out['ovrs']:
        exp = 'elite' if o['v'] >= 90 else 'good' if o['v'] >= 80 else 'fair' if o['v'] >= 65 else 'low'
        assert o['tier'] == exp, o
    assert out['xi'] and out['bench'] > 0, out
    # In form must not share elite cyan text colour.
    if out['form']:
        assert out['form']['color'] != 'rgb(62, 198, 224)', out['form']
        assert out['form']['color'] != 'rgb(122, 215, 232)', out['form']
    assert not errors, errors
    print('rating_1034 OK', out)
