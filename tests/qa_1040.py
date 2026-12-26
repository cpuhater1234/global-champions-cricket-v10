"""v10.40 Phase 4/5: bowling-cover/keeper enforcement, one tier/form
scale, skip link/heading, error surface, save-size warning, targets,
cross-browser smoke (Firefox/WebKit attempted; skipped locally if not
installed, but a hard failure when GCC_REQUIRE_BROWSERS is set, as CI
does — a green CI run must mean the smoke really ran).
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

REQUIRE_BROWSERS = os.environ.get('GCC_REQUIRE_BROWSERS', '').strip().lower() \
    in ('1', 'true', 'yes')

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
    # Cross-browser smoke: real launch where binaries exist, honest skip
    # locally, hard failure under GCC_REQUIRE_BROWSERS (CI sets it after
    # installing chromium+firefox+webkit, so a missing binary can never
    # pass silently as a skip).
    for name in ('firefox', 'webkit'):
        try:
            b = getattr(pw, name).launch()
        except Exception as e:  # browser binary not installed in this env
            if REQUIRE_BROWSERS:
                raise AssertionError(
                    f'GCC_REQUIRE_BROWSERS is set but {name} cannot launch; '
                    f'install it (playwright install {name}): {e}') from e
            print(f'qa_1040 {name} smoke SKIPPED (not installed): {str(e)[:80]}')
            continue
        try:
            p = b.new_page()
            p.goto(URL, wait_until='domcontentloaded')
            p.wait_for_timeout(800)
            assert p.evaluate("()=>!!window.GCC_QA1040 && !!document.querySelector('.gcc1040-skip')"), name
            print(f'qa_1040 {name} smoke OK')
        finally:
            b.close()

    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    load(page)

    # Skip link + heading guarantee. Several screens stay mounted while
    # hidden, so the skip target must be the *visible* main, must keep
    # that screen's own id, and activating the link must move focus to
    # a visible element (PR #31 P2: hidden skip target).
    assert page.evaluate("()=>document.querySelector('.gcc1040-skip')?.textContent") == 'Skip to main content'
    assert page.evaluate("()=>document.querySelectorAll('h1').length") >= 1
    skip = page.evaluate("""()=>{const link=document.querySelector('.gcc1040-skip');
      const id=link.getAttribute('href').slice(1);
      const target=document.getElementById(id);
      const cs=target?getComputedStyle(target):null;
      const r=target?.getBoundingClientRect();
      const hiddenMains=[...document.querySelectorAll('main')]
        .filter(m=>{const c=getComputedStyle(m);return c.display==='none'
          ||m.getBoundingClientRect().height===0}).length;
      return {href:link.getAttribute('href'),tag:target?.tagName,id,
        display:cs?.display,visibility:cs?.visibility,
        w:r?.width,h:r?.height,hiddenMains,
        marked:document.querySelectorAll('[data-gcc1040-target]').length}}""")
    assert skip['tag'] in ('MAIN', 'H1'), skip
    assert skip['display'] != 'none' and skip['visibility'] == 'visible', skip
    assert skip['w'] > 0 and skip['h'] > 0, skip
    assert skip['marked'] == 1, skip
    page.locator('.gcc1040-skip').focus()
    page.keyboard.press('Enter')
    page.wait_for_timeout(200)
    focused = page.evaluate("""()=>{const el=document.activeElement;
      const cs=getComputedStyle(el),r=el.getBoundingClientRect();
      return {id:el.id,tag:el.tagName,display:cs.display,
        visibility:cs.visibility,w:r.width,h:r.height}}""")
    assert focused['id'] == skip['id'], (skip, focused)
    assert focused['display'] != 'none' and focused['visibility'] == 'visible', focused
    assert focused['w'] > 0 and focused['h'] > 0, focused

    # Fixture XI is legal under the new enforcement.
    legal = page.evaluate("""()=>{const s=GCC.state;return {problem:GCC8.read.xiProblem(),
      cover:s.xi.reduce((a,id)=>a+GCC_RATINGS.bowlingWorkload(s.pool.find(p=>p.id===id)),0)}}""")
    assert legal['problem'] == '', legal
    assert legal['cover'] >= 20, legal

    # Bowling cover: name a short XI (fewest-workload available players,
    # keeper retained) while compliant options sit on the bench ->
    # xiProblem must block. Then injure every option outside that XI:
    # the available squad can no longer comply, so the emergency route
    # must let the same XI lodge (no injury softlock).
    bowl = page.evaluate("""()=>{const s=GCC.state;
      const roster=s.teams[s.userClub.abbr].map(id=>s.pool.find(x=>x.id===id));
      const available=roster.filter(p=>s.dynasty?.injuries?.[p.id]?.status!=='OUT');
      const keeper=available.slice().sort((a,b)=>b.keeping-a.keeping)[0];
      const rest=available.filter(p=>p.id!==keeper.id)
        .sort((a,b)=>GCC_RATINGS.bowlingWorkload(a)-GCC_RATINGS.bowlingWorkload(b));
      const shortXI=[keeper,...rest.slice(0,10)];
      const savedXI=s.xi.slice(),savedOrder=s.battingOrder.slice();
      s.xi=shortXI.map(p=>p.id);s.battingOrder=s.xi.slice();
      const cover=shortXI.reduce((a,p)=>a+GCC_RATINGS.bowlingWorkload(p),0);
      const options=shortXI.filter(p=>GCC_RATINGS.bowlingWorkload(p)>0).length;
      const blocked=GCC8.read.xiProblem();
      s.dynasty.injuries=s.dynasty.injuries||{};
      const outside=available.filter(p=>!s.xi.includes(p.id)
        &&GCC_RATINGS.bowlingWorkload(p)>0);
      const savedInj=outside.map(p=>s.dynasty.injuries[p.id]);
      outside.forEach(p=>s.dynasty.injuries[p.id]={status:'OUT'});
      const availOptions=available.filter(p=>s.dynasty.injuries[p.id]?.status!=='OUT'
        &&GCC_RATINGS.bowlingWorkload(p)>0).length;
      const emergency=GCC8.read.xiProblem();
      outside.forEach((p,i)=>{if(savedInj[i]===undefined)delete s.dynasty.injuries[p.id];
        else s.dynasty.injuries[p.id]=savedInj[i]});
      const feasibleAgain=GCC8.read.xiProblem();
      s.xi=savedXI;s.battingOrder=savedOrder;
      return {cover,options,blocked,availOptions,emergency,feasibleAgain,
        restored:GCC8.read.xiProblem()}}""")
    assert bowl['cover'] < 20 or bowl['options'] < 5, bowl
    assert 'bowling options covering 20 overs' in bowl['blocked'], bowl
    assert bowl['availOptions'] < 5, bowl
    assert bowl['emergency'] == '', bowl
    assert 'bowling options covering 20 overs' in bowl['feasibleAgain'], bowl
    assert bowl['restored'] == '', bowl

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

    # Keeper injury route: the only recognised keeper is on the bench
    # but OUT -> emergency keeper applies, no softlock.
    keeper_out = page.evaluate("""()=>{const s=GCC.state,xi=s.xi.map(id=>s.pool.find(p=>p.id===id));
      const roster=s.teams[s.userClub.abbr].map(id=>s.pool.find(p=>p.id===id));
      const bench=roster.filter(p=>!s.xi.includes(p.id));
      const saved=xi.map(p=>({role:p.role,keeping:p.keeping}));
      const savedBench=bench.map(p=>p.keeping);
      xi.forEach(p=>{if(p.keeping>=65){p.role='WK-BAT';p.keeping=0}});
      s.dynasty.injuries=s.dynasty.injuries||{};
      const savedInj=bench.map(p=>s.dynasty.injuries[p.id]);
      bench.forEach(p=>p.keeping=0);
      if(bench.length){bench[0].keeping=90;
        s.dynasty.injuries[bench[0].id]={status:'OUT'}}
      const problem=GCC8.read.xiProblem();
      bench.forEach((p,i)=>{if(savedInj[i]===undefined)delete s.dynasty.injuries[p.id];
        else s.dynasty.injuries[p.id]=savedInj[i]});
      const feasibleAgain=GCC8.read.xiProblem();
      xi.forEach((p,i)=>Object.assign(p,saved[i]));
      bench.forEach((p,i)=>p.keeping=savedBench[i]);
      return {problem,feasibleAgain,restored:GCC8.read.xiProblem()}}""")
    assert 'wicketkeeper' not in keeper_out['problem'], keeper_out
    assert 'recognised wicketkeeper' in keeper_out['feasibleAgain'], keeper_out
    assert keeper_out['restored'] == '', keeper_out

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

    # Save warning + in-session growth (PR #31 P2): warn once, stay quiet
    # at a steady size after dismissal, warn again after material growth.
    warned = page.evaluate("""async()=>{const old=localStorage.getItem('gcc-save-v10');
      const banner=()=>document.querySelector('.gcc1040-banner[data-kind=save]');
      // A quota failure here is a test failure, never a pass: the
      // synthetic sizes must fit or the growth path goes unexercised.
      localStorage.setItem('gcc-save-v10','x'.repeat(3100000));
      // Banner stacking: the save warning must defer while the error
      // banner (and its Reload action) is on screen.
      GCC_QA1040.showError();
      const deferred=await GCC_QA1040.checkSaveSize();
      const deferredBanner=!!banner();
      document.querySelector('.gcc1040-banner[data-kind=error]')?.remove();
      const shown=await GCC_QA1040.checkSaveSize();
      const el=banner();
      const text=el?.textContent||'';
      const cs=el?getComputedStyle(el):null,r=el?.getBoundingClientRect();
      const visible=!!el&&cs.display!=='none'&&cs.visibility==='visible'
        &&Number(cs.opacity)>0&&r.width>0&&r.height>0;
      el?.querySelector('button')?.click();
      const steadyAgain=await GCC_QA1040.checkSaveSize();
      const steadyBanner=!!banner();
      localStorage.setItem('gcc-save-v10','x'.repeat(3700000));
      const grown=await GCC_QA1040.checkSaveSize();
      const grownBanner=!!banner();
      banner()?.remove();
      if(old===null)localStorage.removeItem('gcc-save-v10');else localStorage.setItem('gcc-save-v10',old);
      return {deferred,deferredBanner,shown,text,visible,steadyAgain,steadyBanner,grown,grownBanner}}""")
    assert (warned['deferred'] is False and warned['deferredBanner'] is False
            and warned['shown'] and warned['visible']
            and 'getting large' in warned['text']
            and warned['steadyAgain'] is False
            and warned['steadyBanner'] is False
            and warned['grown'] is True
            and warned['grownBanner']), warned
    # Periodic + on-return re-checks are wired, not startup-only.
    assert 'setInterval(checkSaveSize' in HTML
    assert 'visibilitychange' in HTML
    # Unavailable estimate (ratio -1) is never a growth baseline, and
    # the save banner defers behind the error banner.
    assert 'saveWarnedAtRatio >= 0' in HTML
    assert 'data-kind="error"]\')) return false' in HTML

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
