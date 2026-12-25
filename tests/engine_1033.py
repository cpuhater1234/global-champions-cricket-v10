"""v10.33 engine ownership: resolver, xiRules, presentation stripe, carry-overs."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.33.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')
HTML = GAME.read_text(encoding='utf-8')

assert 'GCCClubResolver' in HTML and 'xiRules' in HTML
assert 'vm.club?.color' not in HTML
assert 'KEEPER_MIN_RATING' not in HTML and 'MIN_BOWLING_OPTIONS' not in HTML
assert 'border-top-color:color-mix(in srgb,' in HTML
assert HTML.index('border-top-color:color-mix(in srgb,') < HTML.index('border-top-color:oklch(from')
assert 'rgba(12, 21, 28, 0.02)' in HTML and 'rgba(12, 21, 28, 0.08)' not in HTML
assert '--gcc-club-accent-safe' in HTML and '--gcc-club-neutral' in HTML
assert '232, 226, 212' not in HTML


def lum(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# Rajasthan diagonal: black ink over #ea1a85 + 2% dark overlay, and the
# plain-pink fallback with no overlay, must both clear 4.5.
rr = [round(0.98 * v + 0.02 * d) for v, d in zip((0xEA, 0x1A, 0x85), (12, 21, 28))]
assert contrast((0, 0, 0), rr) >= 4.5, (rr, contrast((0, 0, 0), rr))
assert contrast((0, 0, 0), (0xEA, 0x1A, 0x85)) >= 4.5


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(GAME.read_bytes())


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', json.loads(SAVE))
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")

    out = page.evaluate("""()=>{
      const s=GCC.state, R=window.GCCClubResolver;
      const before=JSON.stringify(s.userClub);
      const mutated=R.resolveClub(s,{abbr:'XXX',name:s.userClub.name});
      const renamed=R.resolveClub(s,{abbr:s.userClub.abbr,name:'Old Name FC'});
      const hub=GCCSeasonHub.model(s);
      const xi=GCCPlayingXI.model(s);
      const live=GCCLiveMatchday.model({userClub:s.userClub,league:s.league,liveMatch:{battingTeam:{abbr:'XXX',name:s.userClub.name},bowlingTeam:hub.fixtures[0].awayClub}});
      return {
        rules:GCC_RATINGS.xiRules(),
        mutated, renamed,
        unmutated: JSON.stringify(s.userClub)===before,
        hubUser: hub.standings.find(r=>r.club.isUser)?.club,
        hubNext: hub.nextMatch, qualified: hub.postSeason.qualifiedTopFour,
        xiClub: xi.club, xiReady: xi.eligibility.canConfirm, problem: GCC8.read.xiProblem(),
        bowlingOptions: xi.pitchRail.bowlingOptions, profileBowling: GCC8.profile().bowlingOptions,
        liveBatting: live.battingClub || live.battingTeam || null,
        homeMutated: GCCPlayingXI.model({...s, nextFixture:{round:1, home:{abbr:'XXX', name:s.userClub.name, ground:'SCG'}, away:hub.fixtures[0].awayClub}}).nextFixture,
        keeperUnknown: (()=>{ const keep=GCC_RATINGS.isKeeper; GCC_RATINGS.isKeeper=undefined;
          try { const m=GCCPlayingXI.model(s); return {recognised:m.pitchRail.recognisedKeeper, label:m.pitchRail.keeperLabel,
            warnings:m.pitchRail.advisoryWarnings, tone:m.pitchRail.balanceTone, rowKeeper:m.xi[0].keeper}; }
          finally { GCC_RATINGS.isKeeper=keep; } })(),
        clubs: GCC_DATA.clubs.map(c=>({abbr:c.abbr,c:c.c,a:c.a})),
      };
    }""")
    assert out['rules'] == {'xiLimit': 11, 'keeperMinKeeping': 65, 'minBowlingOptions': 5,
                            'outOfRoleFitBelow': 88, 'finalsQualifiers': 4}, out['rules']
    assert out['unmutated'] and out['mutated']['abbr'] == out['xiClub']['abbr'], out
    assert out['renamed']['name'] == out['xiClub']['name'], out
    assert out['hubUser']['abbr'] == out['xiClub']['abbr'] and out['hubUser']['isUser'], out
    assert out['xiClub']['presentation']['color'] == out['xiClub']['color'], out
    assert out['bowlingOptions'] == out['profileBowling'], out
    assert out['liveBatting'] and out['liveBatting']['abbr'] == out['xiClub']['abbr'], out
    assert out['homeMutated']['homeAway'] == 'HOME', out['homeMutated']
    ku = out['keeperUnknown']
    assert ku['recognised'] is None and ku['rowKeeper'] is None, ku
    assert ku['label'] == 'Keeper check unavailable', ku
    assert not any('wicketkeeper' in w.lower() or 'keeper' in w.lower() for w in ku['warnings']), ku

    # Match Sheet stripe: fallback + OKLCH, rendered >=3:1 on paper.
    page.evaluate("()=>GCC8.dispatch('editXI')")
    page.wait_for_selector('#gcc-playing-xi')
    page.wait_for_timeout(400)
    stripe = page.evaluate("""()=>{
      const sh=document.getElementById('gcc-playing-xi').shadowRoot;
      const el=sh.querySelector('.gxi-paper'); const c=getComputedStyle(el);
      const canvas=document.createElement('canvas'); canvas.width=canvas.height=1;
      const ctx=canvas.getContext('2d');
      const rendered=(col)=>{ctx.clearRect(0,0,1,1);ctx.fillStyle=col;ctx.fillRect(0,0,1,1);return [...ctx.getImageData(0,0,1,1).data].slice(0,3)};
      return {style:el.getAttribute('style'), rgb:rendered(c.borderTopColor),
              width:c.borderTopWidth, borderStyle:c.borderTopStyle,
              fallbacks:GCC_DATA.clubs.map(cl=>({abbr:cl.abbr,rgb:rendered(`color-mix(in srgb, ${cl.c} 50%, #0c151c)`)})),
              accents:GCC_DATA.clubs.map(cl=>({abbr:cl.abbr,rgb:rendered(`color-mix(in srgb, ${cl.a} 50%, #f3efe5)`)}))};
    }""")
    assert 'color-mix' in stripe['style'] and 'oklch' in stripe['style'], stripe
    assert stripe['width'] == '4px' and stripe['borderStyle'] == 'solid', stripe
    assert contrast(stripe['rgb'], (0xF3, 0xEF, 0xE5)) >= 3, stripe
    worst = min(contrast(f['rgb'], (0xF3, 0xEF, 0xE5)) for f in stripe['fallbacks'])
    assert worst >= 3, ('sheet fallback worst', worst)
    rr_fb = next(f for f in stripe['fallbacks'] if f['abbr'] == 'RR')
    assert contrast(rr_fb['rgb'], (0xF3, 0xEF, 0xE5)) >= 4.5, ('Rajasthan fallback', rr_fb)
    worst_accent = min(contrast(f['rgb'], (0x16, 0x23, 0x38)) for f in stripe['accents'])
    assert worst_accent >= 3, ('accent fallback worst', worst_accent)
    assert not errors, errors
    page.close(); b.close()
srv.shutdown()
print('engine_1033 OK')
