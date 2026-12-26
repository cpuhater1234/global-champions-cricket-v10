"""v10.41 remainders: CSP meta (PR #28), legacy custom trade
allowance (PR #29), canonical dossier tiers (frozen drift), PR #25
ratingTier fallback audit. Screenshots hub 1280/320."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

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
assert 'regPos <=' not in HTML, 'adapter still decides finals qualification'
assert "if (v >= 90) return 'Elite';" in HTML
for old in ("return 'Star'", "return 'Core'", "return 'Squad'", "return 'Fringe'"):
    assert old not in HTML, f'legacy dossier tier remains: {old}'
# PR #25 deferred ratingTier fallback: canonical 90/80/65 in shipped sheet.
assert "v >= 90 ? 'elite' : v >= 80 ? 'good' : v >= 65 ? 'fair' : 'low'" in HTML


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

with sync_playwright() as pw:
    # CSP must hold in every engine, not just Chromium: load the
    # playable in firefox/webkit and fail on any CSP console violation
    # or page error (hard failure under GCC_REQUIRE_BROWSERS, as CI).
    for name in ('firefox', 'webkit'):
        try:
            b = getattr(pw, name).launch()
        except Exception as e:
            if REQUIRE_BROWSERS:
                raise AssertionError(
                    f'GCC_REQUIRE_BROWSERS is set but {name} cannot launch; '
                    f'install it (playwright install {name}): {e}') from e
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
            p.goto(URL, wait_until='domcontentloaded')
            p.evaluate(
                'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
                'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
            p.reload(wait_until='domcontentloaded')
            p.wait_for_timeout(500)
            p.get_by_role('button', name='Continue career', exact=True).click()
            p.wait_for_function("()=>GCC8.ui.view==='season'")
            p.wait_for_timeout(500)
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
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(500)
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.wait_for_timeout(500)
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
                   'state.qualifiedTopFour = state.regularSeasonPosition <= 4',
                   'JSON.parse(JSON.stringify(v))',
                   'Emergency XI advisory', 'xiAdvisory:()=>userXIAdvisory()',
                   '--gcc-focus-ring-dark', 'focus parity inside Playing XI']:
        assert needle in html, needle

    fix = page.evaluate("""() => {
      const st = GCC.state;
      const other = Object.keys(st.teams).find(a => a !== st.userClub.abbr);
      const keep = {y: st.year, dyn: st.dynasty};
      let pickProblem;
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
      return {pickProblem, frac, suppliedQual,
              dupReason: dup?.xiBlockingReason, suppliedBrief};
    }""")
    # Exact validity, not merely absence of the old both-sides error:
    # an R1-for-R1 swap between two clubs that each own their R1 is
    # a legal package, so packageProblem must return ''.
    assert fix['pickProblem'] == '', fix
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
