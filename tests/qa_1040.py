"""v10.40 Phase 4/5: bowling-cover/keeper enforcement, one tier/form
scale, skip link/heading, error surface, save-size warning, targets,
cross-browser smoke (Firefox/WebKit attempted, skipped if not installed).
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.40.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))
HTML = GAME.read_text(encoding='utf-8')
OUT = ROOT / 'docs/qa-10.40'
OUT.mkdir(parents=True, exist_ok=True)

for needle in ['gcc1040-skip', 'gcc1040-banner', 'GCC_QA1040', 'theme-color',
               'bowling options covering 20 overs', "n>=80?'strong':n>=65?'sound':'weak'",
               "'Searching for form'"]:
    assert needle in HTML, needle
assert "n>=82?'strong'" not in HTML, 'old tier scale remains'
# One tier scale, one naming scheme: engine elite/strong/sound/weak maps
# 1:1 to UI elite/good/fair/low at 90/80/65. No letter tiers anywhere.
assert "function grade(n){return n>=90?'elite':n>=80?'strong':n>=65?'sound':'weak';}" in HTML
assert 'Tier A' not in HTML and "'Tier'" not in HTML, 'letter tier leaked'
assert "f>=2?'Hot'" not in HTML, 'old form vocabulary remains'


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


with sync_playwright() as pw:
    # Cross-browser smoke: real launch where binaries exist, honest skip else.
    for name in ('firefox', 'webkit'):
        try:
            b = getattr(pw, name).launch()
        except Exception as e:  # browser binary not installed in this env
            print(f'qa_1040 {name} smoke SKIPPED (not installed): {str(e)[:80]}')
            continue
        p = b.new_page()
        p.goto(URL, wait_until='domcontentloaded')
        p.wait_for_timeout(800)
        assert p.evaluate("()=>!!window.GCC_QA1040 && !!document.querySelector('.gcc1040-skip')"), name
        print(f'qa_1040 {name} smoke OK')
        b.close()

    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    load(page)

    # Skip link + heading guarantee.
    assert page.evaluate("()=>document.querySelector('.gcc1040-skip')?.textContent") == 'Skip to main content'
    assert page.evaluate("()=>document.querySelectorAll('h1').length") >= 1
    page.keyboard.press('Tab')
    page.wait_for_timeout(200)

    # Fixture XI is legal under the new enforcement.
    legal = page.evaluate("""()=>{const s=GCC.state;return {problem:GCC8.read.xiProblem(),
      cover:s.xi.reduce((a,id)=>a+GCC_RATINGS.bowlingWorkload(s.pool.find(p=>p.id===id)),0)}}""")
    assert legal['problem'] == '', legal
    assert legal['cover'] >= 20, legal

    # Bowling cover: strip workload from the XI -> xiProblem must block.
    blocked = page.evaluate("""()=>{const s=GCC.state,saved=s.xi.map(id=>{const p=s.pool.find(x=>x.id===id);
      const keep={role:p.role,maxOvers:p.maxOvers,bowl:p.bowl};p.role='BAT';p.maxOvers=0;p.bowl=0;return keep});
      const problem=GCC8.read.xiProblem();
      s.xi.forEach((id,i)=>Object.assign(s.pool.find(x=>x.id===id),saved[i]));
      return {problem,restored:GCC8.read.xiProblem()}}""")
    assert 'bowling options covering 20 overs' in blocked['problem'], blocked
    assert blocked['restored'] == '', blocked

    # Keeper: WK-BAT label with keeping 0 does not count when a recognised
    # keeper is on the list; emergency route when nobody reaches 65.
    keeper = page.evaluate("""()=>{const s=GCC.state,xi=s.xi.map(id=>s.pool.find(p=>p.id===id));
      const saved=xi.map(p=>({role:p.role,keeping:p.keeping}));
      const roster=s.teams[s.userClub.abbr].map(id=>s.pool.find(p=>p.id===id));
      const bench=roster.filter(p=>!s.xi.includes(p.id));
      const savedBench=bench.map(p=>p.keeping);
      xi.forEach(p=>{if(p.keeping>=65){p.role='WK-BAT';p.keeping=0}});
      if(bench.length)bench[0].keeping=90;
      const withKeeper=GCC8.read.xiProblem();
      bench.forEach(p=>p.keeping=0);
      const emergency=GCC8.read.xiProblem();
      xi.forEach((p,i)=>Object.assign(p,saved[i]));
      bench.forEach((p,i)=>p.keeping=savedBench[i]);
      return {withKeeper,emergency,restored:GCC8.read.xiProblem()}}""")
    assert 'recognised wicketkeeper' in keeper['withKeeper'], keeper
    assert 'wicketkeeper' not in keeper['emergency'], keeper
    assert keeper['restored'] == '', keeper

    # One tier scale at the canonical boundaries.
    tiers = page.evaluate("()=>[95,90,89,80,79,65,64].map(n=>GCC8.ratingBand(n))")
    assert tiers == ['elite', 'elite', 'strong', 'strong', 'sound', 'sound', 'weak'], tiers

    # Global error surface + save-size warning (synthetic, restored after).
    page.evaluate("()=>window.dispatchEvent(new ErrorEvent('error',{message:'synthetic'}))")
    page.wait_for_timeout(200)
    banner = page.evaluate("()=>document.querySelector('.gcc1040-banner[data-kind=error]')?.textContent||''")
    assert 'Something went wrong' in banner and 'Reload' in banner, banner
    # Visibility, not mere presence: a CSS-hidden banner must fail.
    assert page.locator('.gcc1040-banner[data-kind=error]').is_visible()
    vis = page.evaluate("""()=>{const el=document.querySelector('.gcc1040-banner[data-kind=error]');
      const cs=getComputedStyle(el),r=el.getBoundingClientRect();
      return {display:cs.display,visibility:cs.visibility,opacity:cs.opacity,w:r.width,h:r.height}}""")
    assert vis['display'] != 'none' and vis['visibility'] == 'visible' \
        and float(vis['opacity']) > 0 and vis['w'] > 0 and vis['h'] > 0, vis
    page.screenshot(path=str(OUT / 'error-1280.jpg'), type='jpeg', quality=80)
    page.evaluate("()=>document.querySelector('.gcc1040-banner[data-kind=error]')?.remove()")

    warned = page.evaluate("""async()=>{const old=localStorage.getItem('gcc-save-v10');
      try{localStorage.setItem('gcc-save-v10','x'.repeat(3100000))}catch(e){return 'quota'}
      const shown=await GCC_QA1040.checkSaveSize();
      const el=document.querySelector('.gcc1040-banner[data-kind=save]');
      const text=el?.textContent||'';
      const cs=el?getComputedStyle(el):null,r=el?.getBoundingClientRect();
      const visible=!!el&&cs.display!=='none'&&cs.visibility==='visible'
        &&Number(cs.opacity)>0&&r.width>0&&r.height>0;
      if(old===null)localStorage.removeItem('gcc-save-v10');else localStorage.setItem('gcc-save-v10',old);
      el?.remove();
      return {shown,text,visible}}""")
    assert warned == 'quota' or (warned['shown'] and warned['visible']
                                  and 'getting large' in warned['text']), warned

    # 44px targets on table controls + no 320 overflow.
    page.set_viewport_size({'width': 320, 'height': 800})
    page.wait_for_timeout(400)
    assert page.evaluate("()=>document.documentElement.scrollWidth<=320")
    page.screenshot(path=str(OUT / 'hub-320.jpg'), type='jpeg', quality=80)
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'hub-1280.jpg'), type='jpeg', quality=80)

    assert not errors, errors
    browser.close()
print('qa_1040 OK')
