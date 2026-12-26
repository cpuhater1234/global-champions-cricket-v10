"""v10.41 remainders: CSP meta (PR #28), legacy custom trade
allowance (PR #29), canonical dossier tiers (frozen drift), PR #25
ratingTier fallback audit, engine qualifier cut / strict trade-cap
parsing, and PR #33 parity carried into 10.41 (icon fallback,
tokenised focus ring, shadow-root parity, display tiers, Hampshire
stripe fallback). Screenshots hub 1280/320 and focused selected nav
1280."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, re, threading

REQUIRE_BROWSERS = os.environ.get('GCC_REQUIRE_BROWSERS', '').strip().lower() in ('1', 'true', 'yes')
ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.41.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))
HTML = GAME.read_text(encoding='utf-8')
OUT = ROOT / 'docs/remainders-10.41'
OUT.mkdir(parents=True, exist_ok=True)

assert 'Content-Security-Policy' in HTML
assert "default-src 'none'" in HTML and "connect-src 'none'" in HTML
assert 'customTradeAllowance' in HTML, 'legacy allowance cap missing'
assert 'function seasonTradeCap(abbr)' in HTML, 'engine cap missing'
assert 'standings:()=>Object.values(state.table' in HTML
assert r'of \${read.tradeCap()} trades left' in HTML
assert 'of 2 trades left' not in HTML
assert 'for(const k of Object.keys(target))delete target[k]' in HTML
assert 'capLive' not in HTML, 'adapter still recomputes live allowance'
assert 'finalsQualification:(supplied)=>{' in HTML, 'engine finals read missing'
assert 'finalsQualifiers:()=>finalsQualifierCount()' in HTML, 'engine qualifier read missing'
assert 'state.qualifiedTopFour = state.regularSeasonPosition <= finalsQualifierCount()' in HTML, (
    'finals snapshot still hardcodes qualifier count')
assert 'function qualifiedForFinals()' in HTML, 'UI qualifier helper missing'
for stale in ('state.regularSeasonPosition <= 4', 'pos<=4',
              '(state.regularSeasonPosition || 99) <= 4'):
    assert stale not in HTML, f'hardcoded qualifier cut remains: {stale}'
assert 'regPos <=' not in HTML, 'adapter still decides finals qualification'
assert "if (v >= 90) return 'Elite';" in HTML
for old in ("return 'Star'", "return 'Core'", "return 'Squad'", "return 'Fringe'"):
    assert old not in HTML, f'legacy dossier tier remains: {old}'
# PR #25 deferred ratingTier fallback: canonical 90/80/65 in shipped sheet.
assert "v >= 90 ? 'elite' : v >= 80 ? 'good' : v >= 65 ? 'fair' : 'low'" in HTML
# PR #33 display-label tiers carried into 10.41 (four labels, 90/80/65).
assert "    if (n >= 82) return 'Strong';" not in HTML, 'old display tier helper remains'
assert ("    if (n >= 90) return 'Elite';\n"
        "    if (n >= 80) return 'Strong';\n"
        "    if (n >= 65) return 'Sound';\n"
        "    return 'Weak';") in HTML, 'display tier helper not 4-tier 90/80/65'
assert "return 'Thin'" not in HTML, 'Thin display label remains'
# PR #33 icon fallback escape carried into 10.41: the template must reach
# the generated engine intact instead of being interpolated in outer scope.
assert HTML.count('P[name]||P.cricket') == 1
assert HTML.count(r'\${P[name]||P.cricket}') == 1, 'icon fallback not escaped'
# PR #33 tokenised shell + dark-outline/gold-halo focus ring. The old
# raw-hex/!important rule must not survive in 10.41.
SHELL_CSS = (ROOT / 'src/styles/shell1041.css').read_text(encoding='utf-8')
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', SHELL_CSS), 'raw hex in shell1041.css'
assert (':root :focus-visible{outline:3px solid var(--gcc-focus-ring-dark);'
        'outline-offset:0;box-shadow:0 0 0 5px var(--gcc-focus-ring-light)}') in SHELL_CSS
assert 'outline:3px solid Highlight!important' in SHELL_CSS
assert 'outline:3px solid #e7a842!important' not in SHELL_CSS
assert 'outline:3px solid #e7a842!important' not in HTML, 'old gold !important ring remains'
# PR #33 shadow-root positive-state parity carried into 10.41.
SHADOW_CSS = (ROOT / 'src/styles/playingXi1041.css').read_text(encoding='utf-8')
assert ('.gxi-form-positive,.gxi-tone-positive{border-color:var(--gcc-semantic-positive)}'
        in SHADOW_CSS)
assert ('.gxi-form-positive::before,.gxi-tag.gxi-tone-positive::before{'
        'background:var(--gcc-semantic-positive)}') in SHADOW_CSS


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


def luminance(rgb):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(value) for value in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def save_with_club_colour(value):
    data = json.loads(json.dumps(SAVE))
    state = json.loads(data['gcc-save-v10'])
    snapshot = state['state']
    snapshot['userClub']['c'] = value
    # The header reads userClub.c; the Playing XI resolver reads the
    # club's league entry. Keep both on Hampshire so both stripes test it.
    for club in snapshot.get('league', []):
        if club.get('abbr') == snapshot['userClub'].get('abbr'):
            club['c'] = value
    data['gcc-save-v10'] = json.dumps(state)
    return data


HAMPSHIRE_SAVE = save_with_club_colour('#f3d400')


def load(page, save=None):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
        SAVE if save is None else save)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(500)
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.wait_for_timeout(500)


def check_icon_fallback(page, name):
    icons = page.evaluate("""()=>{
      const known = GCC8.designIcon('cricket');
      const unknown = GCC8.designIcon('no-such-icon');
      return {known, unknown};
    }""")
    assert '<path' in icons['known'] and 'undefined' not in icons['known'], (name, icons)
    assert '<path' in icons['unknown'] and 'undefined' not in icons['unknown'], (name, icons)
    print(f'remainders_1041 {name} icon fallback OK')


def check_focus(page, name, screenshot=False):
    # Keyboard/Tab path to the selected nav: the global tokenised rule
    # must beat the old raw-hex !important ring while preserving the
    # shell1031 inset cyan underline and adding the 5px gold halo.
    page.evaluate("()=>{window.scrollTo(0,0);document.activeElement?.blur()}")
    nav_focus = None
    for _ in range(35):
        page.keyboard.press('Tab')
        nav_focus = page.evaluate("""()=>{
          const el=document.activeElement;
          if(!el||el.tagName!=='BUTTON'||!el.closest('header')
             ||el.getAttribute('aria-current')!=='page')return null;
          const c=getComputedStyle(el);
          return {focusVisible:el.matches(':focus-visible'),
            text:el.textContent.trim(),outlineWidth:c.outlineWidth,
            outlineStyle:c.outlineStyle,outlineColor:c.outlineColor,
            outlineOffset:c.outlineOffset,boxShadow:c.boxShadow,
            insetAccent:c.boxShadow.includes('inset')
              &&c.boxShadow.includes('rgb(62, 198, 224)'),
            goldHalo:c.boxShadow.includes('rgb(231, 168, 66)')
              &&c.boxShadow.includes('5px')};}""")
        if nav_focus:
            break
    assert nav_focus and nav_focus['focusVisible'], (name, nav_focus)
    assert nav_focus['outlineWidth'] == '3px' and nav_focus['outlineStyle'] == 'solid', nav_focus
    assert nav_focus['outlineColor'] == 'rgb(12, 21, 28)', nav_focus
    assert nav_focus['outlineOffset'] in ('0px', '0'), nav_focus
    assert nav_focus['insetAccent'] and nav_focus['goldHalo'], nav_focus
    if screenshot:
        page.screenshot(path=str(OUT / 'focus-1280.jpg'), type='jpeg', quality=80)
    print(f'remainders_1041 {name} focus ring OK')


def check_shadow_parity(page, name):
    # Playing XI shadow root must mirror the focus ring, 44px targets,
    # forced-colours/reduced-motion and positive-state parity.
    page.evaluate("()=>GCC8.dispatch('editXI')")
    page.wait_for_selector('#gcc-playing-xi')
    page.wait_for_timeout(600)
    shadow = page.evaluate("""()=>{
      const sh=document.getElementById('gcc-playing-xi').shadowRoot;
      const css=[...sh.querySelectorAll('style')].map(s=>s.textContent).join(' ');
      const btn=[...sh.querySelectorAll('button')]
        .find(b=>b.getBoundingClientRect().width>0&&!b.disabled);
      btn.focus();
      const c=getComputedStyle(btn);
      const small=[...sh.querySelectorAll('button,summary,select')]
        .filter(e=>{const r=e.getBoundingClientRect();
          return r.width>0&&r.height>0&&(r.width<44||r.height<44)})
        .map(e=>e.textContent.trim().slice(0,24));
      const pos=sh.querySelector('.gxi-form-positive,.gxi-tone-positive');
      const probe=document.createElement('span');
      probe.className='gxi-form gxi-form-positive'; probe.textContent='+2';
      const tag=document.createElement('span');
      tag.className='gxi-tag gxi-tone-positive'; tag.textContent='+2';
      sh.append(probe,tag);
      const positive={
        formBorder:getComputedStyle(probe).borderTopColor,
        formBefore:getComputedStyle(probe,'::before').backgroundColor,
        tagBorder:getComputedStyle(tag).borderTopColor,
        tagBefore:getComputedStyle(tag,'::before').backgroundColor};
      probe.remove(); tag.remove();
      return {focusVisible:btn.matches(':focus-visible'),
        outlineWidth:c.outlineWidth,outlineStyle:c.outlineStyle,
        outlineColor:c.outlineColor,outlineOffset:c.outlineOffset,
        boxShadow:c.boxShadow,positive,
        mirrored:css.includes('QA/a11y parity inside the Playing XI shadow root')
          &&css.includes('@media (forced-colors:active)')
          &&css.includes('@media (prefers-reduced-motion:reduce)')
          &&css.includes('var(--gcc-semantic-positive)'),
        hasPositive:!!pos,small};}""")
    assert shadow['focusVisible'], (name, shadow)
    assert shadow['outlineWidth'] == '3px' and shadow['outlineStyle'] == 'solid', shadow
    assert shadow['outlineColor'] == 'rgb(12, 21, 28)', shadow
    assert shadow['outlineOffset'] in ('0px', '0'), shadow
    assert 'rgb(231, 168, 66)' in shadow['boxShadow'] and '5px' in shadow['boxShadow'], shadow
    green = 'rgb(143, 189, 115)'
    assert shadow['positive'] == {
        'formBorder': green, 'formBefore': green,
        'tagBorder': green, 'tagBefore': green}, (name, shadow)
    assert shadow['mirrored'] and not shadow['small'], (name, shadow)
    print(f'remainders_1041 {name} shadow parity OK')


def check_hampshire(page, name):
    load(page, HAMPSHIRE_SAVE)
    page.evaluate("()=>GCC8.dispatch('editXI')")
    page.wait_for_selector('#gcc-playing-xi')
    page.wait_for_timeout(600)
    stripes = page.evaluate("""()=>{
      const canvas=document.createElement('canvas'); canvas.width=canvas.height=1;
      const ctx=canvas.getContext('2d');
      const rendered=(color)=>{ctx.clearRect(0,0,1,1);ctx.fillStyle=color;ctx.fillRect(0,0,1,1);
        return [...ctx.getImageData(0,0,1,1).data].slice(0,3)};
      const read=(el)=>{const c=getComputedStyle(el);
        return {color:c.borderTopColor,rgb:rendered(c.borderTopColor),
          width:c.borderTopWidth,style:c.borderTopStyle}};
      const h=document.querySelector('header');
      const sh=document.getElementById('gcc-playing-xi')?.shadowRoot;
      const panel=sh?.querySelector('.gxi-paper');
      return {
        header:read(h), panel:read(panel),
        okHeader:CSS.supports('color','oklch(from #f3d400 max(l, 0.58) c h)'),
        okPanel:CSS.supports('color','oklch(from #f3d400 min(l, 0.60) c h)'),
        colorMix:CSS.supports('color','color-mix(in srgb, #f3d400 50%, #f3efe5)'),
        hClamp:rendered('oklch(from #f3d400 max(l, 0.58) c h)'),
        hMix:rendered('color-mix(in srgb, #f3d400 50%, #f3efe5)'),
        pClamp:rendered('oklch(from #f3d400 min(l, 0.60) c h)'),
        pMix:rendered('color-mix(in srgb, #f3d400 50%, #0c151c)'),
      };}""")
    assert stripes['colorMix'], (name, stripes)
    # The color-mix fallback itself must clear 3:1 on both surfaces
    # even when this engine takes the relative-OKLCH clamp branch.
    assert contrast(stripes['hMix'], (0x16, 0x23, 0x38)) >= 3, (
        name, 'header fallback', stripes['hMix'])
    assert contrast(stripes['pMix'], (0xF3, 0xEF, 0xE5)) >= 3, (
        name, 'panel fallback', stripes['pMix'])
    for surf, ok_key, clamp_key, mix_key, bg in (
        ('header', 'okHeader', 'hClamp', 'hMix', (0x16, 0x23, 0x38)),
        ('panel', 'okPanel', 'pClamp', 'pMix', (0xF3, 0xEF, 0xE5)),
    ):
        stripe = stripes[surf]
        assert stripe['width'] == '4px' and stripe['style'] == 'solid', (
            name, surf, stripe)
        expected = stripes[clamp_key if stripes[ok_key] else mix_key]
        assert all(abs(a - b) <= 1 for a, b in zip(stripe['rgb'], expected)), (
            name, surf, stripe, expected)
        ratio = contrast(stripe['rgb'], bg)
        assert ratio >= 3, (name, surf, stripe, round(ratio, 2))
    print(f'remainders_1041 {name} Hampshire stripe OK')


with sync_playwright() as pw:
    # CSP must hold in every engine, not just Chromium: load the
    # playable in firefox/webkit and fail on any CSP console violation
    # or page error (hard failure under GCC_REQUIRE_BROWSERS, CI, or
    # when a binary exists but fails to launch).
    for name in ('firefox', 'webkit'):
        engine = getattr(pw, name)
        exe = Path(engine.executable_path)
        try:
            b = engine.launch()
        except Exception as e:
            if REQUIRE_BROWSERS or 'CI' in os.environ or exe.exists():
                raise AssertionError(
                    f'remainders_1041 {name} launch failed (require={REQUIRE_BROWSERS}): '
                    f'{str(e)[:200]}') from e
            print(f'remainders_1041 {name} CSP SKIPPED (not installed)')
            continue
        try:
            p = b.new_page(viewport={'width': 1280, 'height': 900})
            errs, viols = [], []
            p.on('pageerror', lambda e: errs.append(str(e)))
            p.on('console', lambda m: viols.append(m.text)
                 if 'Content Security Policy' in m.text
                 or 'Content-Security-Policy' in m.text else None)
            p.add_init_script(
                "window.__cspViolations=[];"
                "document.addEventListener('securitypolicyviolation',"
                "e=>window.__cspViolations.push(e.violatedDirective))")
            load(p)
            viols += p.evaluate('()=>window.__cspViolations||[]')
            assert not viols, f'{name} CSP violations: {viols[:3]}'
            # Detector proof: a deliberately blocked external image must
            # raise securitypolicyviolation in this engine.
            p.evaluate("()=>{const i=document.createElement('img');"
                       "i.src='https://example.invalid/csp-probe.png';"
                       "document.body.append(i)}")
            p.wait_for_function(
                "()=>(window.__cspViolations||[]).length>0", timeout=5000)
            assert not errs, f'{name} page errors: {errs[:3]}'
            print(f'remainders_1041 {name} CSP OK')
            check_icon_fallback(p, name)
            check_focus(p, name)
            check_shadow_parity(p, name)
            check_hampshire(p, name)
            assert not errs, f'{name} page errors after Hampshire: {errs[:3]}'
        finally:
            b.close()
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    errors, csp = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: csp.append(m.text)
            if 'Content Security Policy' in m.text
            or 'Content-Security-Policy' in m.text else None)
    page.add_init_script(
        "window.__cspViolations=[];"
        "document.addEventListener('securitypolicyviolation',"
        "e=>window.__cspViolations.push(e.violatedDirective))")
    load(page)
    csp += page.evaluate('()=>window.__cspViolations||[]')
    assert not csp, f'CSP violations: {csp[:3]}'
    # Detector proof in Chromium too (not just firefox/webkit): a
    # deliberately blocked external image must raise
    # securitypolicyviolation, so the zero-violation assert above
    # cannot pass with a dead listener.
    page.evaluate("()=>{const i=document.createElement('img');"
                  "i.src='https://example.invalid/csp-probe.png';"
                  "document.body.append(i)}")
    page.wait_for_function(
        "()=>(window.__cspViolations||[]).length>0", timeout=5000)
    assert not errors, errors[:3]
    print('remainders_1041 chromium CSP OK')
    check_icon_fallback(page, 'chromium')
    check_focus(page, 'chromium', screenshot=True)
    check_shadow_parity(page, 'chromium')
    check_hampshire(page, 'chromium')
    load(page)

    # Legacy custom allowance: cap 4, one deal used -> 3 remaining,
    # brief line shows it. Standard shape still 2-1=1.
    res = page.evaluate("""() => {
      const base = JSON.parse(JSON.stringify(GCC.state));
      const mk = (extra) => Object.assign({}, base, {year: 2009, round: 1,
        dynasty: Object.assign({}, base.dynasty,
          {tradeDealsByYear: {2009: {[base.userClub.abbr]: 1}}})}, extra);
      const legacy = GCCSeasonHub.model(mk({customTradeAllowance: 4}));
      const legacy2 = GCCSeasonHub.model(mk(
        {dynasty: Object.assign({}, base.dynasty,
          {tradeDealsByYear: {2009: {[base.userClub.abbr]: 1}},
           tradeAllowanceByYear: {2009: {[base.userClub.abbr]: 3}}})}));
      const standard = GCCSeasonHub.model(mk({}));
      const brief = legacy.hubBrief.managerBrief.find(l => l.label === 'Trades');
      const tiers = [95, 90, 89, 80, 79, 65, 64].map(v =>
        GCCPlayerDossier.model({playerDossier: {player:
          {id: 1, name: 'Synthetic', ovr: v, ovrTier: 'Star'}}}).identity.ovrTier);
      return {legacy: legacy.tradesRemaining, legacy2: legacy2.tradesRemaining,
              standard: standard.tradesRemaining, brief: brief?.text, tiers};
    }""")
    assert res['legacy'] == 3, res
    assert res['legacy2'] == 2, res
    assert res['standard'] == 1, res
    assert res['brief'] == '3 remaining', res
    assert res['tiers'] == ['Elite', 'Elite', 'Good', 'Good', 'Fair', 'Fair', 'Low'], res
    # Live custom cap: recorded on the live state itself, the engine
    # read (standard cap two) must not hide it. Cap 4, one deal -> 3.
    live = page.evaluate("""() => {
      const st = GCC.state, keep = {y: st.year, r: st.round,
        cap: st.customTradeAllowance,
        deals: st.dynasty?.tradeDealsByYear};
      try {
        st.year = 2009; st.round = 1; st.customTradeAllowance = 4;
        st.dynasty = Object.assign({}, st.dynasty,
          {tradeDealsByYear: {2009: {[st.userClub.abbr]: 1}}});
        return GCCSeasonHub.model().tradesRemaining;
      } finally {
        st.year = keep.y; st.round = keep.r;
        if (keep.cap === undefined) delete st.customTradeAllowance;
        else st.customTradeAllowance = keep.cap;
        st.dynasty = Object.assign({}, st.dynasty,
          {tradeDealsByYear: keep.deals});
      }
    }""")
    assert live == 3, f'live custom cap hidden by engine read: {live}'
    # Engine owns it: GCC8.read.tradeAllowance() itself honours the
    # recorded cap, and falls back to the transaction ledger when
    # tradeDealsByYear was never stored (cap 4, one logged deal -> 3).
    eng = page.evaluate("""() => {
      const st = GCC.state, dyn = st.dynasty;
      const keep = {y: st.year, r: st.round, cap: st.customTradeAllowance};
      try {
        st.year = 2009; st.round = 1; st.customTradeAllowance = 4;
        const other = Object.keys(st.teams).find(a => a !== st.userClub.abbr);
        st.dynasty = Object.assign({}, dyn,
          {tradeDealsByYear: {2009: {[st.userClub.abbr]: 1}}});
        const recorded = GCC8.read.tradeAllowance();
        st.dynasty = Object.assign({}, dyn, {tradeDealsByYear: {},
          transactions: [{year: 2009, type: 'TRADE',
            title: `${st.userClub.abbr} and ${other} make a deal`,
            detail: ''}]});
        const ledger = GCC8.read.tradeAllowance();
        const hubLedger = GCCSeasonHub.model().tradesRemaining;
        const synth = GCCSeasonHub.model(Object.assign({}, st,
          {dynasty: st.dynasty})).tradesRemaining;
        delete st.customTradeAllowance;
        const standard = GCC8.read.tradeAllowance();
        return {recorded, ledger, hubLedger, synth, standard};
      } finally {
        st.year = keep.y; st.round = keep.r; st.dynasty = dyn;
        if (keep.cap === undefined) delete st.customTradeAllowance;
        else st.customTradeAllowance = keep.cap;
      }
    }""")
    assert eng == {'recorded': 3, 'ledger': 3, 'hubLedger': 3,
                   'synth': 3, 'standard': 1}, eng
    extra = page.evaluate("""() => {
      const st = GCC.state;
      const rows = GCC8.read.standings().map(r => r.club.abbr);
      const hubRows = GCCSeasonHub.model().standings.map(r => r.club.abbr);
      const cap = GCC8.read.tradeCap();
      // Backup restore must not inherit keys absent from the backup.
      const keepRaw = GCC8.read.backupRaw();
      delete st.customTradeAllowance;
      const noCapRaw = GCC8.read.backupRaw();
      st.customTradeAllowance = 4;
      const restored = GCC8.read.restoreBackup(noCapRaw);
      const inherited = st.customTradeAllowance;
      GCC8.read.restoreBackup(keepRaw);
      // Finals qualification: engine read decides, adapter consumes.
      const keepPos = st.regularSeasonPosition;
      const keepFinals = st.finals;
      const keepQualified = st.qualifiedTopFour;
      delete st.qualifiedTopFour;
      st.finals = null;
      st.regularSeasonPosition = 4;
      const inFinals = GCC8.read.finalsQualification();
      const hubIn = GCCSeasonHub.model().postSeason.qualifiedTopFour;
      st.regularSeasonPosition = 5;
      const outFinals = GCC8.read.finalsQualification();
      const hubOut = GCCSeasonHub.model().postSeason.qualifiedTopFour;
      st.regularSeasonPosition = null;
      const unknownFinals = GCC8.read.finalsQualification();
      st.regularSeasonPosition = keepPos;
      st.finals = keepFinals;
      if (keepQualified === undefined) delete st.qualifiedTopFour;
      else st.qualifiedTopFour = keepQualified;
      return {rows, hubRows, cap, restored, inherited: inherited ?? null,
        inFinals, hubIn, outFinals, hubOut, unknownFinals};
    }""")
    assert extra['rows'] == extra['hubRows'], extra
    assert extra['restored'] is True and extra['inherited'] is None, extra
    assert extra['inFinals'] is True and extra['hubIn'] is True, extra
    assert extra['outFinals'] is False and extra['hubOut'] is False, extra
    assert extra['unknownFinals'] is None, extra
    html = (ROOT / 'releases/playable/GCC-Unified-10.41.html').read_text()
    for needle in ['delete state.customTradeAllowance',
                   'A player cannot be on both sides of a package',
                   'delete state.qualifiedTopFour;state.xi=[]',
                   'rail.advisoryWarnings.map',
                   'state.xi=[...new Set(state.xi)]',
                   'state.qualifiedTopFour = state.regularSeasonPosition <= finalsQualifierCount()',
                   'JSON.parse(JSON.stringify(v))',
                   'Emergency XI advisory', 'xiAdvisory:()=>userXIAdvisory()',
                   '--gcc-focus-ring-dark', 'focus parity inside Playing XI']:
        assert needle in html, needle

    # Strict trade-cap parser (engine + hub synthetic fallback): only a
    # finite number or non-blank numeric string caps; booleans, arrays,
    # blanks, non-finite or fractional values never invent a cap.
    capres = page.evaluate("""() => {
      const st = GCC.state, keep = {cap: st.customTradeAllowance,
        y: st.year, r: st.round};
      const base = JSON.parse(JSON.stringify(st));
      const mk = (raw) => { const obj = JSON.parse(JSON.stringify(base));
        obj.year = 2009; obj.round = 1;
        obj.dynasty = Object.assign({}, obj.dynasty,
          {tradeDealsByYear: {2009: {[obj.userClub.abbr]: 1}},
           transactions: []});
        obj.customTradeAllowance = raw;
        return GCCSeasonHub.model(obj).tradesRemaining; };
      try {
        st.year = 2009; st.round = 1;
        const cap = {};
        for (const [key, raw] of Object.entries({num: 4, str: '4',
          pad: ' 4 ', blank: '  ', bool: true, arr: [], frac: 1.5,
          inf: Infinity})) {
          st.customTradeAllowance = raw;
          cap[key] = GCC8.read.tradeCap();
        }
        return {cap, synth: {num: mk(4), str: mk('4'), pad: mk(' 4 '),
          blank: mk('  '), bool: mk(true), arr: mk([]),
          frac: mk(1.5), inf: mk(Infinity)}};
      } finally {
        if (keep.cap === undefined) delete st.customTradeAllowance;
        else st.customTradeAllowance = keep.cap;
        st.year = keep.y; st.round = keep.r;
      }
    }""")
    assert capres['cap'] == {'num': 4, 'str': 4, 'pad': 4, 'blank': 2,
                             'bool': 2, 'arr': 2, 'frac': 1, 'inf': 2}, capres
    assert capres['synth'] == {'num': 3, 'str': 3, 'pad': 3, 'blank': 1,
                               'bool': 1, 'arr': 1, 'frac': 0, 'inf': 1}, capres

    # Engine qualifier cut is authoritative for snapshot, engine reads,
    # hub post-season decision and ladder copy; no literal 4 decision.
    qualres = page.evaluate("""() => {
      const orig = GCC_RATINGS.xiRules;
      try {
        GCC_RATINGS.xiRules = () => Object.assign({}, orig.call(GCC_RATINGS),
          {finalsQualifiers: 2});
        const count = GCC8.read.finalsQualifiers();
        const pos2 = GCC8.read.finalsQualification(
          {regularSeasonPosition: 2, finals: null});
        const pos3 = GCC8.read.finalsQualification(
          {regularSeasonPosition: 3, finals: null});
        const st = JSON.parse(JSON.stringify(GCC.state));
        st.round = 14; st.regularSeasonPosition = 3;
        delete st.qualifiedTopFour; st.finals = null;
        const m = GCCSeasonHub.model(st);
        const ladder = m.hubBrief.managerBrief.find(l => l.label === 'Ladder');
        return {count, pos2, pos3, qualified: m.postSeason.qualifiedTopFour,
          positions: m.hubBrief.ladderMini.map(r => r.position),
          ladder: ladder?.text};
      } finally {
        GCC_RATINGS.xiRules = orig;
      }
    }""")
    assert qualres['count'] == 2 and qualres['pos2'] is True, qualres
    assert qualres['pos3'] is False and qualres['qualified'] is False, qualres
    assert qualres['positions'] == [1, 2], qualres
    assert 'clear of 3rd' in (qualres['ladder'] or ''), qualres
    assert '5th' not in (qualres['ladder'] or ''), qualres

    fix = page.evaluate("""() => {
      const st = GCC.state;
      const other = Object.keys(st.teams).find(a => a !== st.userClub.abbr);
      const keep = {y: st.year, dyn: st.dynasty};
      let pickProblem, overlapProblem;
      // The fixture save's full squad has no recognised keeper, which
      // would block any package on squad shape; make the squad
      // legitimately valid (keeper + bowling cover) for this probe
      // and restore every touched rating afterwards.
      const byId = new Map(st.pool.map(pl => [pl.id, pl]));
      const ownPlayers = st.teams[st.userClub.abbr]
        .map(id => byId.get(id)).filter(Boolean);
      const keepRatings = ownPlayers.map(p => [p, p.keeping, p.bowl, p.maxOvers]);
      try {
        if (ownPlayers[0]) ownPlayers[0].keeping = 90;
        ownPlayers.slice(0, 6).forEach(p => {
          p.bowl = Math.max(p.bowl || 0, 80); p.maxOvers = 4; });
        st.year = 2009;
        // Valid same-round fixture: both clubs are in the lottery
        // with an ordinary R1 slot each and no pickOwners override,
        // so each club owns its own R1 (identity round+original
        // club). Clean trade ledger so allowance cannot block.
        st.dynasty = Object.assign({}, st.dynasty,
          {tradeDealsByYear: {}, transactions: [],
           offseason: {phase: 'market', pickOwners: {},
             lottery: [st.userClub.abbr, other],
             ordinaryPickCounts: {[st.userClub.abbr]: 1, [other]: 1},
             draftNeeds: {[st.userClub.abbr]: 1, [other]: 1}}});
        pickProblem = GCC8.read.packageProblem({club: other, give: [],
          take: [], givePicks: ['R1'], takePicks: ['R1'], mid: false});
        overlapProblem = GCC8.read.packageProblem({club: other,
          give: [ownPlayers[0].id], take: [ownPlayers[0].id],
          givePicks: [], takePicks: [], mid: false});
      } finally {
        st.year = keep.y; st.dynasty = keep.dyn;
        keepRatings.forEach(([p, keeping, bowl, maxOvers]) => {
          p.keeping = keeping; p.bowl = bowl; p.maxOvers = maxOvers; });
      }
      const base = JSON.parse(JSON.stringify(st));
      const frac = GCCSeasonHub.model(Object.assign({}, base,
        {year: 2009, round: 1, customTradeAllowance: 1.5,
         dynasty: Object.assign({}, base.dynasty,
           {tradeDealsByYear: {2009: {[base.userClub.abbr]: 1}}})})
        ).tradesRemaining;
      const suppliedQual = GCCSeasonHub.model(Object.assign({}, base,
        {regularSeasonPosition: 4, qualifiedTopFour: undefined,
         finals: null})).postSeason.qualifiedTopFour;
      const dupState = Object.assign({}, base,
        {xi: Array(11).fill(base.xi[0]),
         battingOrder: Array(11).fill(base.xi[0])});
      const dupModel = GCCSeasonHub.model(dupState);
      const dup = dupModel.nextMatch || {xiBlockingReason: dupModel.postSeason.xiBlockingReason || dupModel.hubBrief.managerBrief.find(l=>l.label==='XI')?.text};
      const suppliedBrief = GCCSeasonHub.model(base)
        .hubBrief.managerBrief.find(l => l.label === 'XI')?.text;
      return {pickProblem, overlapProblem, frac, suppliedQual,
              dupReason: dup?.xiBlockingReason, suppliedBrief};
    }""")
    # Exact validity, not merely absence of the old both-sides error:
    # an R1-for-R1 swap between two clubs that each own their R1 is
    # a legal package, so packageProblem must return ''.
    assert fix['pickProblem'] == '', fix
    assert fix['overlapProblem'] == (
        'A player cannot be on both sides of a package.'), fix
    assert fix['frac'] == 0, fix
    assert fix['suppliedQual'] is True, fix
    assert 'duplicate selection' in (fix['dupReason'] or ''), fix
    assert 'Emergency XI advisory' not in (fix['suppliedBrief'] or ''), fix

    page.screenshot(path=str(OUT / 'hub-1280.jpg'), type='jpeg', quality=80)
    page.set_viewport_size({'width': 320, 'height': 700})
    page.wait_for_timeout(400)
    assert page.evaluate('()=>document.documentElement.scrollWidth') <= 320
    page.screenshot(path=str(OUT / 'hub-320.jpg'), type='jpeg', quality=80)
    # Advisory rail: emergency XI warning must be visible text in the
    # Playing XI rail, not only present in the view model.
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.evaluate("""() => {
      const s = GCC.state, by = new Map(s.pool.map(pl => [pl.id, pl]));
      s.teams[s.userClub.abbr].forEach(id => { by.get(id).keeping = 0; });
      GCC8.dispatch('editXI');
    }""")
    page.wait_for_function(
        "() => document.getElementById('gcc-playing-xi')?.shadowRoot"
        "?.textContent.includes('Emergency XI advisory')")
    assert not errors, errors[:3]
    browser.close()
print('remainders_1041 OK')
