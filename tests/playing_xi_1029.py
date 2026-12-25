from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading
ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.29.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != '/': self.send_error(404); return
        self.send_response(200); self.send_header('Content-Type', 'text/html;charset=utf-8'); self.end_headers(); self.wfile.write(GAME.read_bytes())
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'
def seed(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', json.loads(SAVE))
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
def enter(page):
    page.evaluate("()=>GCC8.dispatch('editXI')"); page.wait_for_selector('#gcc-playing-xi'); page.wait_for_timeout(400)
def se(page, js):
    return page.evaluate(f"()=>{{const sh=document.getElementById('gcc-playing-xi')?.shadowRoot;return (function(sh){{{js}}})(sh);}}")
def sheet(b, w=1280, h=900, before=None, **kw):
    page = b.new_page(viewport={'width': w, 'height': h}, **kw); seed(page)
    if before: page.evaluate(before)
    enter(page); return page
def lum(c):
    v = [x / 255 for x in c]; v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
def ratio(a, z):
    x, y = sorted([lum(a), lum(z)], reverse=True); return (x + .05) / (y + .05)
MEASURE = r"""const rgb=c=>{const n=c.match(/[\d.]+/g).map(Number);return c.startsWith('color(')?[n[0]*255,n[1]*255,n[2]*255,n[3]??1]:[n[0],n[1],n[2],n[3]??1]};
return ['[data-focus-key="confirm-xi"]','.gxi-bench-skills','.gxi-bench-row .gxi-meta','.gxi-bench-row .gxi-btn-secondary','.gxi-paper-eyebrow','.gxi-wk','.gxi-name','.gxi-meta'].map(q=>{const e=sh.querySelector(q);let n=e,bg;while(n&&n.nodeType===1){const c=rgb(getComputedStyle(n).backgroundColor);if(c[3]>0.99){bg=c;break}n=n.parentElement||n.getRootNode().host}
return {q,fg:rgb(getComputedStyle(e).color).slice(0,3),bg:(bg||[12,21,28]).slice(0,3)}})"""
STARS = {'name': 'Melbourne Stars', 'abbr': 'STA', 'c': '#18864b', 'a': '#111111', 't': '#ffffff'}
def as_club(abbr):
    pick = "(%s)" % json.dumps(STARS) if abbr == 'STA' else "s.schedule.flatMap(f=>[f.home,f.away]).find(x=>x.abbr==='%s')" % abbr
    return """()=>{const s=GCC.state,old=s.userClub.abbr,c={...s.userClub,...%s};if(c.abbr!==old){s.teams[c.abbr]=s.teams[c.abbr]||[...s.teams[old]];s.userClub=c;s.xi=s.teams[c.abbr].slice(0,11);s.battingOrder=[...s.xi]}GCC8.render(true)}""" % pick
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    # Widths: no overflow, 44px targets, plain slot numbers.
    for w, h in [(1280, 900), (1024, 900), (768, 1024), (390, 844), (320, 720)]:
        page = sheet(b, w, h)
        m = se(page, "const bs=[...sh.querySelectorAll('button')].filter(x=>x.getBoundingClientRect().width>0);"
                     "return {small:bs.filter(x=>{const r=x.getBoundingClientRect();return r.height<44||r.width<44}).map(x=>x.textContent.trim().slice(0,20)),"
                     "slots:[...sh.querySelectorAll('.gxi-slot')].map(x=>x.textContent.trim()),"
                     "benchMeta:parseFloat(getComputedStyle(sh.querySelector('.gxi-bench-row .gxi-meta')).fontSize),"
                     "tags:Math.min(...[...sh.querySelectorAll('.gxi-tag,.gxi-rating,.gxi-form')].map(x=>parseFloat(getComputedStyle(x).fontSize)))}")
        assert m['small'] == [], (w, m['small'])
        assert m['slots'] == [str(i) for i in range(1, 12)], (w, m['slots'])
        # Documented 10px type minimum (--gcc-type-meta), bench meta included.
        assert m['benchMeta'] >= 10, (w, m['benchMeta'])
        # WK/status tags, form tags, rating chips, desktop Form column too.
        assert m['tags'] >= 10, (w, m['tags'])
        assert page.evaluate('()=>document.documentElement.scrollWidth') <= w + 2, w
        page.close()
    page = sheet(b)
    # Flattened surfaces: host/shell/table transparent or base; header band one step.
    surf = se(page, "const bg=q=>getComputedStyle(sh.querySelector(q)).backgroundColor;"
                    "return {host:getComputedStyle(sh.host).backgroundColor,shell:bg('.gxi-shell'),wrap:bg('.gxi-table-wrap'),table:bg('.gxi-table'),head:bg('.gxi-thead-row')}")
    flat = {'rgba(0, 0, 0, 0)', 'rgb(12, 21, 28)'}
    assert surf['host'] in flat and surf['shell'] in flat and surf['wrap'] in flat and surf['table'] in flat, surf
    assert surf['head'] == 'rgb(22, 35, 56)', surf
    # Focus: gold 3px in sheet and shell.
    for _ in range(40):
        page.keyboard.press('Tab'); page.wait_for_timeout(30)
        if se(page, "return sh.activeElement?.dataset.focusKey") == 'team-analysis': break
    assert se(page, "return sh.activeElement?.dataset.focusKey") == 'team-analysis'
    foc = se(page, "const e=sh.querySelector('[data-focus-key=\"team-analysis\"]');const c=getComputedStyle(e);"
                   "return {w:c.outlineWidth,s:c.outlineStyle,col:c.outlineColor,shadow:c.boxShadow}")
    assert foc['w'] == '3px' and foc['s'] == 'solid' and foc['col'] == 'rgb(12, 21, 28)' and 'rgb(231, 168, 66)' in foc['shadow'], foc
    # Two-colour ring: dark band vs paper, gold band vs indigo (WCAG 1.4.11).
    assert ratio([12, 21, 28], [243, 239, 229]) >= 3 and ratio([231, 168, 66], [12, 21, 28]) >= 3
    # Focused SWAP IN on the paper rail carries the same ring, unclipped.
    for _ in range(80):
        page.keyboard.press('Tab'); page.wait_for_timeout(20)
        if (se(page, "return sh.activeElement?.dataset.focusKey") or '').startswith('bench-swap-'): break
    swap = se(page, "const e=sh.activeElement;const c=getComputedStyle(e);const r=e.getBoundingClientRect();"
                    "const rail=sh.querySelector('.gxi-paper').getBoundingClientRect();"
                    "return {key:e.dataset.focusKey,w:c.outlineWidth,col:c.outlineColor,shadow:c.boxShadow,"
                    "inside:r.left-5>=rail.left&&r.right+5<=rail.right}")
    assert swap['key'].startswith('bench-swap-') and swap['w'] == '3px' and swap['col'] == 'rgb(12, 21, 28)' and 'rgb(231, 168, 66)' in swap['shadow'] and swap['inside'], swap
    # Disabled order arrows (row 1 up, row 11 down) stay transparent/dimmed,
    # never the filled disabled style reserved for the main CTA.
    arrows = se(page, "return [...sh.querySelectorAll('.gxi-iconbtn:disabled')].map(e=>{const c=getComputedStyle(e);"
                      "return {key:e.dataset.focusKey,bg:c.backgroundColor,border:c.borderColor,op:c.opacity}})")
    assert len(arrows) >= 2 and all(a['bg'] == 'rgba(0, 0, 0, 0)' and a['border'] == 'rgba(0, 0, 0, 0)'
                                    and float(a['op']) < 1 for a in arrows), arrows
    # Divider spacing restored (v10.27 pb-gutter-sm = 8px above both rules).
    pads = se(page, "return [getComputedStyle(sh.querySelector('.gxi-sheet-head')).paddingBottom,"
                    "getComputedStyle(sh.querySelector('.gxi-paper-head')).paddingBottom]")
    assert pads == ['8px', '8px'], pads
    # Disabled CTA uses the disabled token, not faded club colour.
    se(page, "sh.querySelector('[data-focus-key=\"clear-xi\"]').click()"); page.wait_for_timeout(500)
    dis = se(page, "const e=sh.querySelector('[data-focus-key=\"confirm-xi\"]');const c=getComputedStyle(e);"
                   "return {d:e.disabled,bg:c.backgroundColor,col:c.color,op:c.opacity}")
    assert dis['d'] and dis['bg'] == 'rgb(42, 54, 68)' and dis['col'] == 'rgb(143, 163, 184)' and dis['op'] == '1', dis
    page.close()
    # Dialog scoping: analysis carries the hook and token styling; dossier does not.
    page = sheet(b)
    se(page, "sh.querySelector('[data-focus-key=\"team-analysis\"]').click()"); page.wait_for_timeout(700)
    dlg = page.evaluate("()=>{const d=document.querySelector('dialog[open]');return d?{kind:d.dataset.dialog,bg:getComputedStyle(d).backgroundColor,top:getComputedStyle(d).borderTopColor}:null}")
    assert dlg and dlg['kind'] == 'teamAnalysis' and dlg['bg'] == 'rgb(12, 21, 28)' and dlg['top'] == 'rgb(62, 198, 224)', dlg
    page.keyboard.press('Escape'); page.wait_for_timeout(400)
    se(page, "sh.querySelector('.gxi-identity').click()"); page.wait_for_timeout(700)
    dlg2 = page.evaluate("()=>{const d=document.querySelector('dialog[open]');return d?{kind:d.dataset.dialog,bg:getComputedStyle(d).backgroundColor}:null}")
    assert dlg2 and dlg2['kind'] != 'teamAnalysis', dlg2
    page.close()
    # Reduced motion removes row transition.
    page = sheet(b, reduced_motion='reduce')
    tr = se(page, "return getComputedStyle(sh.querySelector('.gxi-row')).transitionDuration")
    assert tr in ('0s', '0.00001s'), tr
    page.close()
    # Behaviour against 10.29 (mirrors playing_xi_1025): two-step bench swap,
    # saved batting order, dialog focus return, lodge to matchday.
    page = sheet(b)
    def st():
        return page.evaluate("()=>{const s=GCC.state;return{xi:s.xi.slice(),order:s.battingOrder.slice(),"
                             "pending:s.pendingSwapIn??s.teamRoom?.pendingSwapInId??null,"
                             "bench:s.teams[s.userClub.abbr].filter(id=>!s.xi.includes(id)),"
                             "modal:GCC8.ui.modal,view:GCC8.ui.view,tab:GCC8.ui.seasonTab,problem:GCC8.read.xiProblem()}}")
    def active():
        return se(page, "return sh.activeElement?.dataset.focusKey")
    before = st()
    assert len(before['xi']) == 11 and before['bench'] and before['problem'] == '', before
    incoming, outgoing = before['bench'][0], before['order'][0]
    page.locator(f'button[data-focus-key="bench-swap-{incoming}"]').click(); page.wait_for_timeout(300)
    assert st()['pending'] == incoming, st()
    # Mid-swap disabled paper labels (Chosen / Swap In) stay readable:
    # dark ink on paper, effective contrast >= 4.5 after opacity blending.
    labels = se(page, "return [...sh.querySelectorAll('.gxi-paper .gxi-btn:disabled')].map(e=>{"
                      "const c=getComputedStyle(e);return {t:e.textContent.trim(),col:c.color,op:c.opacity,bg:c.backgroundColor}})")
    assert labels and any(l['t'] == 'Chosen' for l in labels), labels
    for l in labels:
        fg = [int(x) for x in l['col'].strip('rgb()').split(',')]
        op = float(l['op']); paper = [232, 226, 213]
        blend = [round(fg[i] * op + paper[i] * (1 - op)) for i in range(3)]
        assert l['bg'] == 'rgba(0, 0, 0, 0)' and ratio(blend, paper) >= 4.5, (l, blend)
    assert page.locator('button[data-focus-key="banner-cancel-swap"]').count() == 1
    assert page.locator('button[data-action="REPLACE_XI"]').count() == 11
    assert se(page, "return sh.querySelector('[data-focus-key=\"confirm-xi\"]').disabled")
    assert active() == f'replace-{outgoing}', active()
    page.locator(f'button[data-focus-key="replace-{outgoing}"]').click(); page.wait_for_timeout(300)
    s = st()
    assert s['pending'] is None and incoming in s['xi'] and outgoing in s['bench'] and s['problem'] == '', s
    assert active() == f'xi-player-{incoming}', active()
    # Batting-order move persists after reload + Continue.
    first = s['order'][0]
    page.locator(f'button[data-focus-key="move-down-{first}"]').click(); page.wait_for_timeout(300)
    moved = st()['order']
    assert moved[0] != first and moved[1] == first, moved
    assert active() == f'move-down-{first}', active()
    page.wait_for_timeout(900)  # autosave debounce, as in 1025
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>['season','team'].includes(GCC8.ui.view)")
    assert page.evaluate("()=>GCC.state.battingOrder.slice()") == moved
    if page.evaluate("()=>GCC8.ui.view") != 'team':
        enter(page)
    else:
        page.wait_for_selector('#gcc-playing-xi'); page.wait_for_timeout(400)
    # Dialog focus returns to its opener after Escape.
    page.locator('button[data-focus-key="team-analysis"]').click(); page.wait_for_timeout(500)
    assert st()['modal'] == 'teamAnalysis', st()
    page.keyboard.press('Escape')
    page.wait_for_function("()=>GCC8.ui.modal===null"); page.wait_for_timeout(300)
    assert active() == 'team-analysis', active()
    # Lodge returns to the season matchday view.
    assert not se(page, "return sh.querySelector('[data-focus-key=\"confirm-xi\"]').disabled")
    page.locator('button[data-focus-key="confirm-xi"]').click()
    page.wait_for_function("()=>GCC8.ui.view==='season'"); page.wait_for_timeout(300)
    assert [st()['view'], st()['tab']] == ['season', 'matchday'], st()
    page.close()

    # --- v10.29 stabilisation ---
    # Exactly one GCCPlayingXI definition / playingXiCSS in the built file.
    html = GAME.read_text()
    assert html.count('window.GCCPlayingXI = {') == 1
    assert html.count('window.playingXiCSS=') == 1
    assert "bind('autoPick'" in html
    page = b.new_page(viewport={'width': 1280, 'height': 900}); seed(page)
    # B: route bridge attached; season route + view model populated.
    bridge = page.evaluate("()=>({r:GCC8._routeBridgeRenderWrapped,d:GCC8._routeBridgeDispatchWrapped,route:GCCRoutes.lastRoute,vm:!!GCCRoutes.lastViewModel})")
    assert bridge == {'r': True, 'd': True, 'route': 'season', 'vm': True}, bridge
    # C: Season Hub against the real save shape.
    hub = page.evaluate("()=>{const vm=GCCSeasonHub.model(GCC.state);return {standings:vm.standings.length,roster:vm.squadInfo.roster.length,inXI:vm.squadInfo.roster.filter(r=>r.inXI).length,fx0:vm.fixtures[0],qualified:vm.postSeason.qualifiedTopFour,trades:vm.tradesRemaining,route:vm.postSeason.primaryRoute,acts:vm.actions.map(a=>a.type),bat:vm.battingStats.length,bowl:vm.bowlingStats.length,topBat:vm.battingStats[0]}}")
    assert hub['standings'] == 8 and hub['roster'] == 15 and hub['inXI'] == 11, hub
    assert hub['fx0']['awayClub']['name'] == 'Mumbai Indians' and hub['fx0']['awayClub']['isUser'] is False, hub
    assert hub['fx0']['ground'] == 'SCG', hub
    # Fixture: round 14 complete, engine regularSeasonPosition=1 -> finals.
    assert hub['qualified'] is True and hub['route'] == '@09' and 'ENTER_FINALS' in hub['acts'], hub
    assert hub['trades'] is None, hub
    assert hub['bat'] > 0 and hub['bowl'] > 0 and hub['topBat']['runs'] > 0, hub
    # Dispatch names must be real engine binds (no preMatch/team-from-season/review-from-season).
    src = (ROOT / 'src/adapters/seasonHub1029.js').read_text()
    for bad in ["dispatch('preMatch')", "dispatch('team')", "dispatch('review')"]:
        assert bad not in src, bad
    for good in ["dispatch('editXI')", "dispatch('prepare')", "dispatch('postSeason')"]:
        assert good in src, good
    # VM shape vs contracts (required keys).
    shape = page.evaluate("()=>{const xi=GCCPlayingXI.model(GCC.state);const hub=GCCSeasonHub.model(GCC.state);"
                          "return {xi:Object.keys(xi),desk:Object.keys(xi.desk),hub:Object.keys(hub)}}")
    for k in ['year','context','returnRoute','seasonLabel','progress','club','desk','xi','bench','pitchRail','eligibility','actions']:
        assert k in shape['xi'], (k, shape)
    assert 'advisoryTitle' in shape['desk'], shape
    for k in ['standings','fixtures','squadInfo','postSeason','tradesRemaining','nextMatch']:
        assert k in shape['hub'], (k, shape)
    # D comparison: UI gating agrees with engine xiProblem where available.
    cmp_ = page.evaluate("()=>{const vm=GCCPlayingXI.model(GCC.state);return {problem:GCC8.read.xiProblem(),can:vm.eligibility.canConfirm,blocking:vm.eligibility.blockingReasons}}")
    assert (cmp_['problem'] == '') == cmp_['can'], cmp_
    enter(page)
    # A: advisory title is not Keeper advisory for next-match copy; eyebrow renamed.
    adv = se(page, "return {title:sh.querySelector('.gxi-callout-title')?.textContent,eyebrow:sh.querySelector('.gxi-paper-eyebrow')?.textContent}")
    assert adv['eyebrow'] == "SELECTORS' DESK", adv
    assert adv['title'] in (None, 'Next match', 'Keeper advisory'), adv
    if adv['title'] == 'Keeper advisory':
        assert 'keeper' in se(page, "return sh.querySelector('.gxi-callout p').textContent").lower()
    # A: tag tones are per-tag (OUT OF ROLE alert + IN FORM positive differ),
    # missing club/ground renders, live-region text stable across rerender.
    tones = page.evaluate("""()=>{const vm=GCCPlayingXI.model(GCC.state);
      vm.xi[0].status=[{text:'Out of role',tone:'alert'},{text:'In form',tone:'positive'}];
      vm.xi[0].outOfRole=true; vm.club=undefined; vm.pitchRail.ground=undefined;
      const host=document.createElement('div'); const sh=host.attachShadow({mode:'open'});
      const c=document.createElement('div'); sh.appendChild(c); document.body.appendChild(host);
      window.renderPlayingXI(c,vm,()=>{});
      const tags=[...sh.querySelectorAll('.gxi-tag')].filter(e=>['Out of role','In form'].includes(e.textContent.trim())).map(e=>e.className);
      const live1=sh.querySelector('[data-xi-live]')?.textContent;
      window.renderPlayingXI(c,vm,()=>{});
      const live2=sh.querySelector('[data-xi-live]')?.textContent;
      const ground=sh.querySelector('.gxi-paper-body')?.textContent;
      host.remove(); return {tags,live1,live2,ground}}""")
    assert any('gxi-tone-alert' in t for t in tones['tags']) and any('gxi-tone-positive' in t for t in tones['tags']), tones
    assert tones['live1'] and tones['live1'] == tones['live2'], tones
    assert '—' in tones['ground'], tones
    # A: auto-pick goes through dispatch (clear, then Auto-Pick restores 11).
    se(page, "sh.querySelector('[data-focus-key=\"clear-xi\"]').click()"); page.wait_for_timeout(400)
    assert page.evaluate("()=>GCC.state.xi.length") == 0
    se(page, "sh.querySelector('[data-focus-key=\"auto-pick\"]').click()"); page.wait_for_timeout(500)
    assert page.evaluate("()=>GCC.state.xi.length") == 11
    page.close()
    # All-club contrast sweep incl. Stars.
    page = sheet(b)
    clubs = page.evaluate("()=>[...new Set(GCC.state.schedule.flatMap(f=>[f.home.abbr,f.away.abbr]))]"); page.close()
    assert len(clubs) >= 8, clubs
    for abbr in clubs + ['STA']:
        page = sheet(b, before=as_club(abbr))
        for m in se(page, MEASURE):
            assert ratio(m['fg'], m['bg']) >= 4.5, (abbr, m, round(ratio(m['fg'], m['bg']), 2))
        print('contrast', abbr, 'ok')
        page.close()
    b.close(); srv.shutdown(); print('playing_xi_1029 OK')
