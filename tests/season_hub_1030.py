from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.30.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')
CONTRACT = ROOT / 'contracts/SeasonHubViewModel.ts'


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(GAME.read_bytes())


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'

contract = CONTRACT.read_text(encoding='utf-8')
assert 'fifties: number | null;' in contract, contract
assert 'hundreds: number | null;' in contract, contract

html = GAME.read_text(encoding='utf-8')
assert 'fifties: null,' in html and 'hundreds: null,' in html
assert 'fifties: Number(r.st.fifties ?? 0)' not in html

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
        json.loads(SAVE),
    )
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    result = page.evaluate("""()=>{
      const s = GCC.state;
      const sample = Object.values(s.playerSeasonStats || {})[0] || {};
      const vm = GCCSeasonHub.model(s);
      const league = GCCSeasonHub.model({...s, seasonHub: {statsScope: 'league-leaders'}});
      return {
        sampleKeys: Object.keys(sample),
        batting: vm.battingStats.map(r => ({fifties: r.fifties, hundreds: r.hundreds})),
        leagueBatting: league.battingStats.map(r => ({fifties: r.fifties, hundreds: r.hundreds})),
      };
    }""")
    assert 'fifties' not in result['sampleKeys'] and 'hundreds' not in result['sampleKeys'], result
    assert len(result['batting']) > 0, result
    assert all(r['fifties'] is None and r['hundreds'] is None for r in result['batting']), result
    assert all(r['fifties'] is None and r['hundreds'] is None for r in result['leagueBatting']), result
    page.close()
    b.close()

srv.shutdown()
print('season_hub_1030 OK')
