"""v10.46 Phase 6 slice 2: qualification snapshot authority.

Engine GCC8.read.finalsQualification() is the single authority:
recorded decision counts only as a real boolean; crafted truthy
values ("false", 1, {}) fall through to position vs qualifier count.
Unknown position returns null. Supplied-state shapes are checked
first, then live state (PR #46): the fixture career resumes on the
Season Hub route with hub/engine qualification matching, a crafted
live recorded value decides by position, and replaying round 14
through finishRegularSeason() records a real boolean decision.
Excluded club (CodeRabbit Verify): forcing the fixture club to 6th
and clicking "Season Review" opens the review directly (CPU finals
resolved offscreen, champion known), not the Finals Bracket.
No page errors.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

SAVE = json.loads(Path('tests/fixtures/sav.json').read_text(encoding='utf-8'))

URL = 'file://' + os.path.abspath('releases/playable/GCC-Unified-10.46.html')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                          args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.wait_for_function(
        "window.GCC8 && window.GCC8.read && "
        "typeof window.GCC8.read.finalsQualification === 'function'",
        timeout=15000)
    out = page.evaluate("""() => {
      const q = (st) => window.GCC8.read.finalsQualification(st);
      return {
        count: window.GCC8.read.finalsQualifiers(),
        recordedTrueOut: q({qualifiedTopFour: true, regularSeasonPosition: 6, finals: null}),
        recordedFalseIn: q({qualifiedTopFour: false, regularSeasonPosition: 2, finals: null}),
        craftedStringIn: q({qualifiedTopFour: 'false', regularSeasonPosition: 2, finals: null}),
        craftedStringOut: q({qualifiedTopFour: 'false', regularSeasonPosition: 6, finals: null}),
        craftedOneOut: q({qualifiedTopFour: 1, regularSeasonPosition: 6, finals: null}),
        craftedObjOut: q({qualifiedTopFour: {}, regularSeasonPosition: 6, finals: null}),
        finalsSnapshotFalse: q({qualifiedTopFour: true, regularSeasonPosition: 2,
                                finals: {qualifiedTopFour: false}}),
        finalsCrafted: q({regularSeasonPosition: 6,
                          finals: {qualifiedTopFour: 'false'}}),
        posIn: q({regularSeasonPosition: 2, finals: null}),
        posOut: q({regularSeasonPosition: 6, finals: null}),
        unknown: q({regularSeasonPosition: null, finals: null}),
        unknownCrafted: q({qualifiedTopFour: 'false',
                           regularSeasonPosition: null, finals: null}),
      };
    }""")
    assert out['count'] >= 1, out
    assert out['recordedTrueOut'] is True, out
    assert out['recordedFalseIn'] is False, out
    # Crafted truthy recorded values must not decide qualification.
    assert out['craftedStringIn'] is True, out   # via position 2
    assert out['craftedStringOut'] is False, out  # via position 6
    assert out['craftedOneOut'] is False, out
    assert out['craftedObjOut'] is False, out
    assert out['finalsSnapshotFalse'] is False, out
    assert out['finalsCrafted'] is False, out
    assert out['posIn'] is True and out['posOut'] is False, out
    assert out['unknown'] is None and out['unknownCrafted'] is None, out

    # --- Live state: fixture career on the Season Hub route. ---
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_function(
        "()=>{const r=window.GCC8?.read;"
        "if(r?.storageReady && !r.storageReady())return false;"
        "const b=[...document.querySelectorAll('button')].find(x=>"
        "x.innerText.trim().toLowerCase().startsWith('continue career'));"
        "return !!b && !b.disabled}", timeout=15000)
    page.evaluate(
        "()=>[...document.querySelectorAll('button')].find(x=>"
        "x.innerText.trim().toLowerCase().startsWith('continue career'))"
        ".click()")
    page.wait_for_function("()=>GCC8.ui.view==='season'", timeout=15000)
    page.wait_for_function(
        "()=>window.GCCRoutes.lastRoute==='season' && "
        "window.GCCRoutes.lastViewModel?.postSeason", timeout=15000)
    live = page.evaluate("""() => {
      const vm = window.GCCRoutes.lastViewModel;
      return {
        route: window.GCCRoutes.lastRoute,
        view: GCC8.ui.view,
        engine: GCC8.read.finalsQualification(),
        hub: GCCSeasonHub.model().postSeason.qualifiedTopFour,
        vmQualified: vm.postSeason.qualifiedTopFour,
        primaryRoute: vm.postSeason.primaryRoute,
        engineRows: GCC8.read.standings().map(r => r.club.abbr),
        hubRows: vm.standings.map(r => r.club.abbr),
        position: GCC.state.regularSeasonPosition,
        recorded: GCC.state.qualifiedTopFour ?? null,
      };
    }""")
    # Season Hub route matching: route, view-model and engine agree.
    assert live['route'] == 'season' and live['view'] == 'season', live
    assert live['engine'] is True and live['hub'] is True, live
    assert live['vmQualified'] is True, live
    assert live['primaryRoute'] == '@09', live
    assert live['engineRows'] == live['hubRows'], live
    assert live['position'] == 1 and live['recorded'] is None, live

    # Crafted live recorded value must not decide: position rules,
    # in the engine read and the Season Hub model alike.
    crafted = page.evaluate("""() => {
      const st = GCC.state;
      st.qualifiedTopFour = 'false';
      st.regularSeasonPosition = 6;
      st.finals = null;
      return {
        engine: GCC8.read.finalsQualification(),
        hub: GCCSeasonHub.model().postSeason.qualifiedTopFour,
      };
    }""")
    assert crafted == {'engine': False, 'hub': False}, crafted

    # finishRegularSeason() recorded decision: replay round 14 from
    # a stale crafted snapshot; the recorded value must become the
    # engine's real boolean, matching hub and route view-model.
    finished = page.evaluate("""() => {
      const st = GCC.state;
      st.round = 13;
      st.qualifiedTopFour = 'false';
      st.regularSeasonPosition = 6;
      GCC.playNextRound(false, false);
      return {
        round: st.round,
        recorded: st.qualifiedTopFour,
        recordedType: typeof st.qualifiedTopFour,
        position: st.regularSeasonPosition,
        engine: GCC8.read.finalsQualification(),
        hub: GCCSeasonHub.model().postSeason.qualifiedTopFour,
      };
    }""")
    assert finished['round'] == 14, finished
    assert finished['recordedType'] == 'boolean', finished
    assert finished['recorded'] is True and finished['position'] == 1, finished
    assert finished['engine'] is True and finished['hub'] is True, finished
    page.wait_for_function(
        "()=>window.GCCRoutes.lastRoute==='season' && "
        "window.GCCRoutes.lastViewModel?.postSeason?.qualifiedTopFour===true",
        timeout=15000)

    # --- Excluded club: Season Review must not show Finals first. ---
    excluded = page.evaluate("""() => {
      const st = GCC.state;
      st.round = 14;
      st.regularSeasonPosition = 6;
      st.qualifiedTopFour = false;
      st.finals = null;
      delete st.champion;
      // Make the ladder agree: swap the user club's row with 6th.
      const rows = GCC8.read.standings();
      const me = st.userClub.abbr, sixth = rows[5].club.abbr;
      const a = st.table[me], c = st.table[sixth];
      for (const k of ['pts', 'w', 'l', 'nrr']) [a[k], c[k]] = [c[k], a[k]];
      GCC8.render();
      return {
        standings: GCC8.read.standings().map(r => r.club.abbr),
        engine: GCC8.read.finalsQualification(),
        hub: GCCSeasonHub.model().postSeason,
      };
    }""")
    assert excluded['standings'][5] == 'SIX', excluded
    assert excluded['engine'] is False, excluded
    assert excluded['hub']['qualifiedTopFour'] is False, excluded
    assert excluded['hub']['primaryRoute'] == '@10', excluded
    assert excluded['hub']['primaryLabel'] == 'Season Review', excluded
    page.wait_for_function(
        "()=>[...document.querySelectorAll('button')].some(x=>"
        "x.offsetParent && /season review/i.test(x.innerText))",
        timeout=15000)
    page.evaluate(
        "()=>[...document.querySelectorAll('button')].find(x=>"
        "x.offsetParent && /season review/i.test(x.innerText)).click()")
    page.wait_for_function("()=>GCC8.ui.view==='review'", timeout=15000)
    review = page.evaluate("""() => ({
      view: GCC8.ui.view,
      route: window.GCCRoutes.lastRoute,
      finalsStage: GCC.state.finals?.stage ?? null,
      champion: GCC.state.champion?.abbr ?? null,
      text: document.body.innerText,
    })""")
    assert review['view'] == 'review' and review['route'] == 'review', review
    # CPU finals still resolved offscreen so the review/archive know
    # the champion; the bracket screen is simply not shown first.
    assert review['finalsStage'] == 'done' and review['champion'], review
    assert 'Season 2008 Review' in review['text'], review['text'][:2000]
    assert 'Finals Bracket' not in review['text'], review['text'][:2000]
    assert not errs, errs
    b.close()
print('phase6_1046 OK', out, live, finished)
