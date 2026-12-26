"""v10.41 remainders: CSP meta (PR #28), legacy custom trade
allowance (PR #29), canonical dossier tiers (frozen drift), PR #25
ratingTier fallback audit. Screenshots hub 1280/320."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.41.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))
HTML = GAME.read_text(encoding='utf-8')
OUT = ROOT / 'docs/remainders-10.41'
OUT.mkdir(parents=True, exist_ok=True)

assert 'Content-Security-Policy' in HTML
assert "default-src 'none'" in HTML and "connect-src 'none'" in HTML
assert 'customTradeAllowance' in HTML, 'legacy allowance cap missing'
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
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    errors, csp = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: csp.append(m.text)
            if 'Content Security Policy' in m.text else None)
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(500)
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.wait_for_timeout(500)
    assert not csp, f'CSP violations: {csp[:3]}'
    assert not errors, errors[:3]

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

    page.screenshot(path=str(OUT / 'hub-1280.jpg'), type='jpeg', quality=80)
    page.set_viewport_size({'width': 320, 'height': 700})
    page.wait_for_timeout(400)
    assert page.evaluate('()=>document.documentElement.scrollWidth') <= 320
    page.screenshot(path=str(OUT / 'hub-320.jpg'), type='jpeg', quality=80)
    assert not errors, errors[:3]
    browser.close()
print('remainders_1041 OK')
