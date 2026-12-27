"""v10.43 audit remainders: one XI keeper advisory, aligned
fixture Scorecard actions (320/390/1280)."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading
ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.43.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))
assert 'shell1043' in GAME.read_text(encoding='utf-8') or \
    'margin-left:auto' in GAME.read_text(encoding='utf-8')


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


def click(page, label):
    ok = page.evaluate(
        """n=>{const b=[...document.querySelectorAll('button')]
        .find(x=>x.offsetParent&&x.innerText.trim().toLowerCase()
        .startsWith(n));if(b){b.click();return true}return false}""",
        label)
    page.wait_for_timeout(650)
    return ok


def menu(page):
    page.evaluate(
        """()=>{const b=document.querySelector('[class*=_hudMenuToggle_]');
        const vis=[...document.querySelectorAll('button')]
        .some(x=>x.offsetParent&&x.innerText.trim()==='FIXTURES');
        if(b&&!vis)b.click()}""")
    page.wait_for_timeout(300)


KEEPER = """()=>{const out=[];const walk=r=>{
  for(const e of r.querySelectorAll('*')){
    if(e.shadowRoot)walk(e.shadowRoot);
    if(e.checkVisibility()&&e.children.length===0&&
       /specialist (wicket)?keeper|Emergency XI advisory|Keeper advisory/i
       .test(e.textContent))out.push(e.textContent.trim())}};
  walk(document.body);return out}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                          args=['--no-sandbox'])
    for w, h in [(1280, 900), (390, 844), (320, 700)]:
        page = b.new_page(viewport={'width': w, 'height': h})
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(URL, wait_until='domcontentloaded')
        page.evaluate(
            'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
            'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
        page.reload(wait_until='domcontentloaded')
        page.wait_for_timeout(600)
        assert click(page, 'continue career')
        page.wait_for_function("()=>GCC8.ui.view==='season'")
        # Hub brief keeps the engine advisory (owner decision, 10.41).
        hub = page.evaluate("()=>document.body.innerText")
        assert 'Emergency XI advisory' in hub, (w, 'hub advisory missing')
        menu(page)
        assert click(page, 'fixtures')
        xs = page.evaluate(
            """()=>[...document.querySelectorAll('button')]
            .filter(e=>e.checkVisibility()&&e.innerText.trim()==='Scorecard')
            .map(e=>Math.round(e.getBoundingClientRect().x))""")
        assert len(xs) >= 10, (w, xs)
        assert len(set(xs)) == 1, (w, 'scorecard column', xs)
        assert page.evaluate(
            "()=>document.documentElement.scrollWidth") <= w, w
        # Mid-season so the restored Next match callout has a
        # commitment to show alongside the keeper advisory.
        page.evaluate("()=>{GCC.state.round=3;GCC8.dispatch('editXI')}")
        page.wait_for_timeout(800)
        assert page.evaluate("()=>GCC8.ui.view") == 'team'
        keeper = page.evaluate(KEEPER)
        assert len(keeper) == 1, (w, keeper)
        assert 'keeps (keeping' in keeper[0], (w, keeper)
        assert 'match can proceed' in keeper[0], (w, keeper)
        leaves = page.evaluate(
            """()=>{const sr=document.getElementById('gcc-playing-xi')
            ?.shadowRoot;return sr?[...sr.querySelectorAll('*')]
            .filter(e=>e.children.length===0)
            .map(e=>e.textContent.trim()).filter(Boolean):[]}""")
        commitment = page.evaluate("()=>GCC8.nextCommitment()")
        assert commitment, (w, 'no next commitment at round 3')
        assert 'Next match' in leaves, (w, leaves[-12:])
        assert commitment in leaves, (w, commitment, leaves[-12:])
        assert len(page.evaluate(KEEPER)) == 1, w
        assert errs == [], (w, errs)
        page.close()
    b.close()
print('audit_1043 OK')
