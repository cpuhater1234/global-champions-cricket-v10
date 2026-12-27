"""Save migration check: released 10.34 -> 10.42.

A save written by GCC-Unified-10.34.html must load unchanged in
GCC-Unified-10.42.html via Continue career, stay playable there, and
persist across a reload, with zero page errors in either build.

Fixture provenance: tests/fixtures/sav.json is a played 2008 season
(round 14 complete, real playerSeasonStats). It is only the seed:
this test loads it into the 10.34 build, clicks Enter Finals there so
10.34 itself re-saves (asserted via the save stamp / meta timestamp
moving past the fixture's), captures that exact localStorage, and
injects it verbatim into a fresh 10.42 context. State compared across
the migration: year, round, club, every club's roster, the user XI
and batting order, the full table, and every player's season stats.

Usage: python tests/migration_1034_1042.py
"""
import http.server
import json
import os
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'releases/playable/GCC-Unified-10.34.html'
NEW = ROOT / 'releases/playable/GCC-Unified-10.42.html'
FILES = {'/10.34': OLD, '/10.42': NEW}
FIXTURE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))

SNAPSHOT_JS = """() => {
  const s = GCC.state;
  const byId = id => s.pool.find(p => p.id === id);
  return {
    view: window.GCC8?.ui?.view,
    year: s.year,
    round: s.round,
    club: { abbr: s.userClub.abbr, name: s.userClub.name },
    teams: s.teams,
    rosterNames: s.teams[s.userClub.abbr].map(id => byId(id)?.name),
    xi: s.xi,
    battingOrder: s.battingOrder,
    table: Object.fromEntries(Object.entries(s.table).map(([abbr, t]) =>
      [abbr, { p: t.p, w: t.w, l: t.l, pts: t.pts, nrr: t.nrr,
               runsFor: t.runsFor, runsAgainst: t.runsAgainst,
               ballsFor: t.ballsFor, ballsAgainst: t.ballsAgainst }])),
    playerSeasonStats: s.playerSeasonStats,
    regularSeasonPosition: s.regularSeasonPosition,
    champion: s.champion,
    finalsStage: s.finals?.stage || null,
    poolSize: s.pool.length,
  };
}"""


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        f = FILES.get(self.path)
        if not f:
            self.send_error(404)
            return
        b = f.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(b)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}'


def seed_and_continue(page, path, storage):
    page.goto(URL + path, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'localStorage.setItem(k,x)}', storage)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(600)
    page.evaluate(
        "()=>{const b=[...document.querySelectorAll('button')]"
        ".find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));"
        "if(!b)throw new Error('no Continue career button');b.click()}")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                          args=['--no-sandbox'])
    errs = []

    # --- 10.34: load the played-season fixture, advance into Finals so
    # the released build itself writes the save we migrate. ---
    ctx_old = b.new_context(viewport={'width': 1280, 'height': 900})
    old = ctx_old.new_page()
    old.on('pageerror', lambda e: errs.append(f'10.34: {e}'))
    seed_storage = {k: v for k, v in FIXTURE.items() if k != 'gcc-active-tab'}
    seed_and_continue(old, '/10.34', seed_storage)
    old.wait_for_function("() => GCC8.ui.view === 'season'")
    before = old.evaluate(SNAPSHOT_JS)
    assert before['finalsStage'] is None, before['finalsStage']
    old.get_by_role('button', name='Enter Finals').first.click(timeout=10000)
    old.wait_for_function("() => GCC8.ui.view === 'finals' && GCC.state.finals?.stage === 'ready'")
    old.wait_for_timeout(1000)  # autosave debounce
    pre = old.evaluate(SNAPSHOT_JS)
    migrated = old.evaluate(
        "() => Object.fromEntries(Object.entries(localStorage))")
    ctx_old.close()

    # The captured save must be one 10.34 wrote, not the fixture passed
    # through: finals entered, screen/meta/stamp all moved on.
    save = json.loads(migrated['gcc-save-v10'])
    fixture_save = json.loads(FIXTURE['gcc-save-v10'])
    assert save['version'] == 10, save['version']
    assert save['currentScreen'] == 'finals', save['currentScreen']
    assert save['state']['finals']['stage'] == 'ready'
    assert (save['state']['dynasty']['saveStamp']
            != fixture_save['state']['dynasty']['saveStamp']), '10.34 did not re-save'
    meta = json.loads(migrated['gcc_dynasty_meta_v10'])
    assert meta['screen'] == 'finals' and meta['club']['abbr'] == pre['club']['abbr'], meta
    print(f"10.34 wrote save: {pre['year']} {pre['club']['name']} "
          f"round {pre['round']}, finals {pre['finalsStage']}, "
          f"{len(migrated['gcc-save-v10'])} bytes, keys {sorted(migrated)}")

    # --- 10.42: fresh context, inject the 10.34 localStorage verbatim,
    # Continue career, and require identical state. ---
    ctx_new = b.new_context(viewport={'width': 1280, 'height': 900})
    page = ctx_new.new_page()
    page.on('pageerror', lambda e: errs.append(f'10.42: {e}'))
    seed_and_continue(page, '/10.42', migrated)
    page.wait_for_function("() => GCC8.ui.view === 'finals'")
    page.wait_for_timeout(800)
    assert page.locator('#gccLoadError').count() == 0, '10.42 rejected the 10.34 save'
    post = page.evaluate(SNAPSHOT_JS)
    assert post == pre, {k: (pre[k], post[k]) for k in pre if pre[k] != post[k]}
    leader = max(post['table'].items(), key=lambda kv: kv[1]['pts'])
    print(f"10.42 Continue preserved state: year {post['year']}, "
          f"club {post['club']['name']}, roster {len(post['rosterNames'])} "
          f"({post['rosterNames'][0]} .. {post['rosterNames'][-1]}), "
          f"XI {len(post['xi'])}, table leader {leader[0]} "
          f"{leader[1]['w']}W-{leader[1]['l']}L {leader[1]['pts']}pts, "
          f"stats for {len(post['playerSeasonStats'])} players, "
          f"pool {post['poolSize']}, finals {post['finalsStage']}")

    # --- Play/advance in 10.42: play the semi-final through the UI,
    # then reload and require the advanced state to persist. ---
    page.locator('[data-finals-action]').first.click(timeout=10000)
    # Winning the toss leaves pendingToss set with the user as winner;
    # GCC8.ui.modal does not reliably report the toss dialog, so check
    # the engine state (bounded wait for the toss/match to settle).
    page.wait_for_function(
        "() => GCC.state.pendingToss?.winner === GCC.state.userClub.abbr"
        " || GCC.state.finals?.stage !== 'ready'"
        " || GCC8.ui.view === 'live'",
        timeout=15000)
    if page.evaluate(
            "() => GCC.state.pendingToss?.winner === GCC.state.userClub.abbr"):
        assert page.evaluate("() => GCC8.dispatch('tossBat')"), 'tossBat dispatch failed'
        page.wait_for_function(
            "() => !GCC.state.pendingToss"
            " || GCC.state.pendingToss.winner !== GCC.state.userClub.abbr",
            timeout=15000)
    assert page.evaluate("() => GCC8.dispatch('matchSkip')"), 'matchSkip dispatch failed'
    page.wait_for_function(
        "() => GCC.state.finals && GCC.state.finals.stage !== 'ready'", timeout=15000)
    page.wait_for_timeout(1000)  # autosave debounce
    advanced = page.evaluate(SNAPSHOT_JS)
    assert advanced['finalsStage'] != pre['finalsStage'], advanced['finalsStage']
    print(f"10.42 advanced: finals {pre['finalsStage']} -> {advanced['finalsStage']}, "
          f"view {advanced['view']}")

    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(600)
    page.evaluate(
        "()=>{const btn=[...document.querySelectorAll('button')]"
        ".find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));"
        "if(!btn)throw new Error('no Continue career after reload');btn.click()}")
    page.wait_for_timeout(1500)
    assert page.locator('#gccLoadError').count() == 0, 'reload rejected the advanced save'
    reloaded = page.evaluate(SNAPSHOT_JS)
    assert reloaded == advanced, \
        {k: (advanced[k], reloaded[k]) for k in advanced if advanced[k] != reloaded[k]}
    print(f"10.42 reload persisted: view {reloaded['view']}, "
          f"finals {reloaded['finalsStage']}, year {reloaded['year']}, "
          f"club {reloaded['club']['name']}, "
          f"stats for {len(reloaded['playerSeasonStats'])} players")

    assert errs == [], errs
    ctx_new.close()
    b.close()
print('migration_1034_1042 OK (zero page errors)')
