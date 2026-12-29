"""Retirement farewell crash regression (10.42, also in released 10.34).

The offseason screen called the undefined buildRetirementFarewell(...)
whenever the user's club had a retiree, so Start Offseason crashed.

Fixture provenance: tests/fixtures/sav.json is a played 2008 season
(14 rounds, real playerSeasonStats). This test only moves two roster
players' career exitYear to 2008 so they retire at Start Offseason;
all runs/wickets asserted below are read back from the history the
game itself records (dynasty.playerCareer after archiveSeason), never
hand-written. One retiree has recorded stats, the other has none, so
both farewell lines are asserted exactly:
  "Name retires: X season(s), Y runs, Z wickets."
  "Name retires."

Usage: python tests/retirement_farewell_1042.py [playable.html]
Pointing it at the pre-fix 10.42/10.34 build must fail (undefined
buildRetirementFarewell / crash), which is the old-build check.
"""
import http.server
import json
import os
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'releases/playable/GCC-Unified-10.42.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))

html = GAME.read_text(encoding='utf-8')
# Undefined-name scan: the call site must have a definition in the build.
assert html.count('buildRetirementFarewell') >= 2, 'buildRetirementFarewell called but never defined'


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

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(600)
    page.evaluate(
        "()=>{const b=[...document.querySelectorAll('button')]"
        ".find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));b&&b.click()}")
    page.wait_for_function("()=>GCC8.ui.view==='season'")

    result = page.evaluate("""() => {
      const s = GCC.state;
      const roster = s.teams[s.userClub.abbr].map(id => s.pool.find(p => p.id === id));
      const withStats = roster.find(p => (s.playerSeasonStats[p.id] || {}).runs > 0);
      const noStats = roster.find(p => !s.playerSeasonStats[p.id]);
      if (!withStats || !noStats) return { error: 'fixture roster shape changed' };
      withStats.dynastyCareer.exitYear = s.year;
      noStats.dynastyCareer.exitYear = s.year;
      let error = null;
      try { Dynasty.beginOffseason(); } catch (e) { error = String(e); }
      const career = (s.dynasty.playerCareer || {})[withStats.id] || null;
      return {
        error,
        year: s.year,
        retirements: (s.dynasty.offseason || {}).retirements || [],
        withStats: { id: withStats.id, name: withStats.name, career },
        noStats: { id: noStats.id, name: noStats.name },
        historyYears: (s.dynasty.history || []).map(h => h.year),
      };
    }""")
    assert not result.get('error'), result
    # Reload into the saved offseason: Continue must land on the
    # offseason screen (this is the Start Offseason crash surface).
    page.wait_for_timeout(800)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(600)
    page.evaluate(
        "()=>{const b=[...document.querySelectorAll('button')]"
        ".find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));b&&b.click()}")
    page.wait_for_timeout(1500)

    career = result['withStats']['career']
    assert career and career['seasons'] >= 1, result
    season_word = 'season' if career['seasons'] == 1 else 'seasons'
    expected_full = (f"{result['withStats']['name']} retires: {career['seasons']} "
                     f"{season_word}, {career['runs']} runs, {career['wickets']} wickets.")
    expected_plain = f"{result['noStats']['name']} retires."
    retired_ids = {r['id'] for r in result['retirements']}
    assert result['withStats']['id'] in retired_ids, result
    assert result['noStats']['id'] in retired_ids, result

    text = page.evaluate("() => document.body.innerText")
    assert 'RETIREMENTS & FAREWELLS' in text.upper(), text[:2000]
    assert expected_full in text, (expected_full, text[:3000])
    assert expected_plain in text, (expected_plain, text[:3000])
    assert errs == [], errs
    print('farewell with history:', expected_full)
    print('farewell without history:', expected_plain)

    # Crafted-save guard (Greptile P2): dynastyRetired is read by
    # truthiness, so "false"/1 must not silently retire a player; the
    # save validator rejects non-boolean values outright.
    assert "typeof p.dynastyRetired!=='boolean'" in html, 'dynastyRetired boolean guard missing'
    for crafted in ('false', 1):
        save = json.loads(SAVE['gcc-save-v10'])
        save['state']['pool'][0]['dynastyRetired'] = crafted
        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        p2 = ctx.new_page()
        p2.on('pageerror', lambda e: errs.append(str(e)))
        p2.goto(URL, wait_until='domcontentloaded')
        p2.evaluate(
            'v=>{localStorage.clear();localStorage.setItem("gcc-save-v10",v)}',
            json.dumps(save))
        p2.reload(wait_until='domcontentloaded')
        p2.wait_for_timeout(800)
        p2.evaluate(
            "()=>{const b=[...document.querySelectorAll('button')]"
            ".find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));b&&b.click()}")
        p2.locator('#gccLoadError').wait_for(state='visible', timeout=5000)
        assert p2.locator('#gccLoadError').count() == 1, \
            f'dynastyRetired={crafted!r} save was not rejected'
        assert p2.evaluate("() => window.GCC8?.ui?.view") != 'season', \
            f'dynastyRetired={crafted!r} save loaded into season view'
        print(f'crafted dynastyRetired={crafted!r} rejected')
        ctx.close()
    # Market-phase save case: tests/fixtures/retirement_market_1034_save.json
    # is a save already left in the 2009 offseason market phase.
    market_raw = (ROOT / 'tests/fixtures/retirement_market_1034_save.json').read_text(encoding='utf-8')
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    p2 = ctx.new_page()
    p2.on('pageerror', lambda e: errs.append(str(e)))
    p2.goto(URL, wait_until='domcontentloaded')
    p2.evaluate('v=>{localStorage.clear();localStorage.setItem("gcc-save-v10",v)}', market_raw)
    p2.reload(wait_until='domcontentloaded')
    p2.wait_for_timeout(800)
    p2.evaluate(
        "()=>{const b=[...document.querySelectorAll('button')]"
        ".find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));b&&b.click()}")
    p2.wait_for_function("()=>GCC8.ui.view==='dynasty'")
    text = p2.evaluate("() => document.body.innerText")
    assert 'RETIREMENTS & FAREWELLS' in text.upper(), text[:2000]
    assert 'Shaun Pollock retires: 1 season, 148 runs, 26 wickets.' in text, (text[:3000])
    assert 'Brad Hodge retires: 1 season, 514 runs, 0 wickets.' in text, (text[:3000])
    print('market-phase save farewell lines: Shaun Pollock / Brad Hodge')
    ctx.close()
    assert errs == [], errs
    b.close()
print('retirement_farewell_1042 OK')
