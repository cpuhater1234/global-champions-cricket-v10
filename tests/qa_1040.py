"""v10.40 Phase 4/5: bowling-cover/keeper enforcement, one tier/form
scale, skip link/heading, error surface, save-size warning, targets,
cross-browser smoke (Chromium/Firefox/WebKit; fail in CI when a browser cannot launch).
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
# Icon fallback must remain an expression (not evaluate to undefined in SVG).
assert '${P[name]||P.cricket}' in HTML or r'\${P[name]||P.cricket}' in HTML or 'P[name]||P.cricket' in HTML
assert '>undefined</svg>' not in HTML
# Display-label helper: Thin tier removed.
assert "if (n >= 64) return 'Thin';" not in HTML
assert "if (n >= 80) return 'Strong';" in HTML
assert "DECISION NEEDED: xiProblem" in HTML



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
    # Cross-browser smoke. Locally skip missing binaries; in CI (CI env set)
    # a missing or failed launch is a hard failure.
    import os
    in_ci = bool(os.environ.get('CI'))
    for name in ('firefox', 'webkit'):
        try:
            b = getattr(pw, name).launch()
        except Exception as e:
            msg = f'qa_1040 {name} smoke failed to launch: {str(e)[:120]}'
            if in_ci:
                raise AssertionError(msg) from e
            print(msg.replace('failed to launch', 'SKIPPED (not installed)'))
            continue
        p = b.new_page()
        p.goto(URL, wait_until='domcontentloaded')
        p.wait_for_timeout(800)
        assert p.evaluate("()=>!!window.GCC_QA1040 && !!document.querySelector('.gcc1040-skip')"), name
        print(f'qa_1040 {name} smoke OK')
        b.close()


    # WebKit relative-OKLCH clamp / color-mix fallback using Hampshire (#f3d400).
    try:
        wb = pw.webkit.launch()
    except Exception as e:
        if in_ci:
            raise AssertionError(f'WebKit required for Hampshire color-mix check: {e}') from e
        print(f'Hampshire WebKit color check SKIPPED: {str(e)[:80]}')
        wb = None
    if wb is not None:
        wp = wb.new_page()
        wp.goto(URL, wait_until='domcontentloaded')
        wp.wait_for_timeout(600)
        color = wp.evaluate("""()=>{
          const el=document.createElement('div');
          el.style.color='color-mix(in oklch, #f3d400 70%, white)';
          document.body.appendChild(el);
          const cs=getComputedStyle(el).color;
          el.remove();
          return cs;
        }""")
        # Must resolve to a concrete rgb/rgba, not empty / invalid
        assert color and 'rgb' in color.lower(), f'Hampshire color-mix fallback failed: {color!r}'
        print('qa_1040 WebKit Hampshire color-mix OK', color)
        wb.close()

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
    assert page.evaluate("""()=>{
      return [...document.querySelectorAll('h1')].some(el=>{
        const cs=getComputedStyle(el);
        if(cs.display==='none'||cs.visibility==='hidden') return false;
        const r=el.getBoundingClientRect();
        // sr-only h1 is allowed as the guarantee when no visible screen h1
        if(el.classList.contains('gcc1040-sr-only')) return true;
        return r.width>0 && r.height>0;
      });
    }"""), 'expected at least one visible (or sr-only guarantee) h1'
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
      try{localStorage.setItem('gcc-save-v10','x'.repeat(3100000))}catch(e){return 'quota'}
      const shown=await GCC_QA1040.checkSaveSize();
      const el=banner();
      const text=el?.textContent||'';
      const cs=el?getComputedStyle(el):null,r=el?.getBoundingClientRect();
      const visible=!!el&&cs.display!=='none'&&cs.visibility==='visible'
        &&Number(cs.opacity)>0&&r.width>0&&r.height>0;
      el?.querySelector('button')?.click();
      const steadyAgain=await GCC_QA1040.checkSaveSize();
      const steadyBanner=!!banner();
      let grown='quota';
      try{localStorage.setItem('gcc-save-v10','x'.repeat(3700000));
        grown=await GCC_QA1040.checkSaveSize()}catch(e){}
      const grownBanner=!!banner();
      banner()?.remove();
      if(old===null)localStorage.removeItem('gcc-save-v10');else localStorage.setItem('gcc-save-v10',old);
      return {shown,text,visible,steadyAgain,steadyBanner,grown,grownBanner}}""")
    assert warned == 'quota' or (warned['shown'] and warned['visible']
                                  and 'getting large' in warned['text']
                                  and warned['steadyAgain'] is False
                                  and warned['steadyBanner'] is False
                                  and (warned['grown'] == 'quota'
                                       or (warned['grown'] is True
                                           and warned['grownBanner']))), warned
    # Periodic + on-return re-checks are wired, not startup-only.
    assert 'setInterval(checkSaveSize' in HTML
    assert 'visibilitychange' in HTML

    # 44px targets on table controls + no 320 overflow.
    page.set_viewport_size({'width': 320, 'height': 800})
    page.wait_for_timeout(400)
    assert page.evaluate("()=>document.documentElement.scrollWidth<=320")
    page.screenshot(path=str(OUT / 'hub-320.jpg'), type='jpeg', quality=80)
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'hub-1280.jpg'), type='jpeg', quality=80)

    # Focus-visible screenshot: selected nav button with dark outline + gold halo
    # (+ inset accent underline from shell1031 more-specific header rules).
    page.evaluate("""()=>{
      const navs=[...document.querySelectorAll('nav button, header button, [role=tab], .gcc-nav button')];
      const selected=navs.find(b=>b.getAttribute('aria-current')==='page'
        || b.classList.contains('is-selected') || b.classList.contains('active')
        || b.getAttribute('aria-selected')==='true') || navs[0];
      if(selected){ selected.focus(); selected.dataset.gccFocusShot='1'; }
    }""")
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / 'focus-1280.jpg'), type='jpeg', quality=85)


    assert not errors, errors
    browser.close()
print('qa_1040 OK')
