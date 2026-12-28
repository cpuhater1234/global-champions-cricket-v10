"""v10.46 Phase 6 slice 2: qualification snapshot authority.

Engine GCC8.read.finalsQualification() is the single authority:
recorded decision counts only as a real boolean; crafted truthy
values ("false", 1, {}) fall through to position vs qualifier count.
Unknown position returns null. Supplied-state shapes are checked
first, then live state (PR #46): the fixture career resumes on the
Season Hub route with hub/engine qualification matching, a crafted
live recorded value decides by position, and replaying round 14
through finishRegularSeason() records a real boolean decision --
including stale-boolean snapshots in both directions (stale false
finishing 1st records true; stale true, in both
state.qualifiedTopFour and state.finals.qualifiedTopFour, finishing
6th records false).
Restored decision routing (PR #46 final findings): a recorded
qualified=true at 6th shows hub "Enter Finals" (@09) and clicking
it enters the Finals Bracket without archiving the season; routing
follows the engine decision, not the position. Bracket seeding
(PR #46 P1): finals.top includes the user club as 4th seed
(displacing the ladder's 4th), and symmetrically a recorded
qualified=false inside the top four is excluded from the CPU
finals bracket, the 5th club promoted.
CodeRabbit minors: finals copy says "seeded", not "finished", for
the bracket seed (6th-place qualifier seeded 4th); archive
finalsApp follows the engine decision (recorded non-qualifier
finishing 1st archives finals=false); a round-14 Power Surge
re-simulation refreshes the recorded qualification snapshot
instead of leaving it stale against the new ladder.
Excluded club (CodeRabbit Verify): forcing the fixture club to 6th
with qualified=false and clicking "Season Review" opens the review
directly (CPU finals resolved offscreen, champion known), not the
Finals Bracket. The Greptile supplied-state-only thread is stale:
these live checks are the verification.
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
    def continue_career(page, storage):
        page.evaluate(
            'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
            'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', storage)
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

    continue_career(page, SAVE)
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

    # finishRegularSeason() recorded decision, stale boolean false:
    # replay round 14 finishing 1st; the stale false must not decide,
    # the recorded value becomes the engine's real boolean true.
    finished = page.evaluate("""() => {
      const st = GCC.state;
      st.round = 13;
      st.qualifiedTopFour = false;
      st.finals = {qualifiedTopFour: false};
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

    # Stale boolean true, other outcome: replay round 14 with the
    # ladder rigged so the user club finishes 6th whatever the last
    # result; stale true in both snapshot places must not decide.
    stale_true = page.evaluate("""() => {
      const st = GCC.state;
      const me = st.userClub.abbr;
      const others = Object.keys(st.table).filter(a => a !== me);
      others.forEach((abbr, i) => {
        st.table[abbr].pts = i < 5 ? 40 - i : 0;
      });
      st.table[me].pts = 10;
      st.round = 13;
      st.qualifiedTopFour = true;
      st.finals = {qualifiedTopFour: true};
      st.regularSeasonPosition = 1;
      GCC.playNextRound(false, false);
      return {
        round: st.round,
        recorded: st.qualifiedTopFour,
        recordedType: typeof st.qualifiedTopFour,
        finalsRecorded: st.finals?.qualifiedTopFour ?? null,
        position: st.regularSeasonPosition,
        standings: GCC8.read.standings().map(r => r.club.abbr),
        engine: GCC8.read.finalsQualification(),
        hub: GCCSeasonHub.model().postSeason.qualifiedTopFour,
      };
    }""")
    assert stale_true['round'] == 14, stale_true
    assert stale_true['recordedType'] == 'boolean', stale_true
    assert stale_true['recorded'] is False, stale_true
    assert stale_true['finalsRecorded'] is None, stale_true
    assert stale_true['position'] == 6, stale_true
    assert stale_true['standings'][5] == 'SIX', stale_true
    assert stale_true['engine'] is False and stale_true['hub'] is False, \
        stale_true

    # --- Restored qualified=true at 6th: Enter Finals, no archive. ---
    restored = page.evaluate("""() => {
      const st = GCC.state;
      st.round = 14;
      st.regularSeasonPosition = 6;
      st.qualifiedTopFour = true;
      st.finals = null;
      delete st.champion;
      GCC8.render();
      return {
        standings: GCC8.read.standings().map(r => r.club.abbr),
        engine: GCC8.read.finalsQualification(),
        hub: GCCSeasonHub.model().postSeason,
        archived: !!(st.dynasty?.archivedYears?.[st.year]),
        history: st.dynasty?.history?.length ?? 0,
        text: document.body.innerText,
      };
    }""")
    assert restored['standings'][5] == 'SIX', restored
    # Hub display follows the decision too, not the 6th-place ladder.
    assert 'FINALS QUALIFIED' in restored['text'].upper(), \
        restored['text'][:2000]
    assert 'ELIMINATED' not in restored['text'].upper(), \
        restored['text'][:2000]
    assert restored['engine'] is True, restored
    assert restored['hub']['qualifiedTopFour'] is True, restored
    assert restored['hub']['primaryRoute'] == '@09', restored
    assert restored['hub']['primaryLabel'] == 'Enter Finals', restored
    assert restored['archived'] is False, restored
    page.wait_for_function(
        "()=>[...document.querySelectorAll('button')].some(x=>"
        "x.offsetParent && /enter finals/i.test(x.innerText))",
        timeout=15000)
    page.evaluate(
        "()=>[...document.querySelectorAll('button')].find(x=>"
        "x.offsetParent && /enter finals/i.test(x.innerText)).click()")
    page.wait_for_function("()=>GCC8.ui.view==='finals'", timeout=15000)
    entered = page.evaluate("""() => ({
      view: GCC8.ui.view,
      route: window.GCCRoutes.lastRoute,
      finalsStage: GCC.state.finals?.stage ?? null,
      finalsTop: GCC.state.finals?.top?.map(c => c.abbr) ?? null,
      archived: !!(GCC.state.dynasty?.archivedYears?.[GCC.state.year]),
      history: GCC.state.dynasty?.history?.length ?? 0,
      text: document.body.innerText,
      intro: document.getElementById('finalsIntro')?.textContent ?? '',
      story: document.getElementById('finalsStory')?.textContent ?? '',
    })""")
    assert entered['view'] == 'finals' and entered['route'] == 'finals', \
        entered
    assert entered['finalsStage'] == 'ready', entered
    # Bracket seeding honours the recorded decision: user club is
    # in finals.top as 4th seed, ladder 4th displaced, no dupes.
    assert entered['finalsTop'] is not None \
        and len(entered['finalsTop']) == 4, entered
    assert len(set(entered['finalsTop'])) == 4, entered
    assert entered['finalsTop'][3] == 'SIX', entered
    assert entered['finalsTop'][:3] == restored['standings'][:3], \
        (entered, restored)
    assert restored['standings'][3] not in entered['finalsTop'], \
        (entered, restored)
    # Entering Finals must not archive the season on the way through.
    assert entered['archived'] is False, entered
    assert entered['history'] == restored['history'], entered
    assert 'Finals' in entered['text'], entered['text'][:2000]
    # Seed is not finishing position: 6th-place qualifier seeded 4th.
    assert 'seeded 4th' in entered['intro'].lower(), entered
    assert 'you finished 4th' not in entered['intro'].lower(), entered
    assert 'are seeded' in entered['story'].lower(), entered
    assert 'finished 4th' not in entered['story'].lower(), entered
    assert 'Season Review' not in entered['text'], entered['text'][:2000]

    # Excluded case in a fresh context: the career save lives in
    # IndexedDB, so a localStorage snapshot cannot rewind this page.
    ctx2 = b.new_context(viewport={'width': 1280, 'height': 900})
    page = ctx2.new_page()
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    continue_career(page, SAVE)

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
      finalsTop: GCC.state.finals?.top?.map(c => c.abbr) ?? null,
      champion: GCC.state.champion?.abbr ?? null,
      text: document.body.innerText,
    })""")
    assert review['view'] == 'review' and review['route'] == 'review', review
    # CPU finals still resolved offscreen so the review/archive know
    # the champion; the bracket screen is simply not shown first.
    assert review['finalsStage'] == 'done' and review['champion'], review
    assert 'Season 2008 Review' in review['text'], review['text'][:2000]
    assert 'Finals Bracket' not in review['text'], review['text'][:2000]
    assert 'SIX' not in (review['finalsTop'] or []), review

    # Symmetric seeding: recorded qualified=false while the ladder
    # has the user club in the top four -- CPU finals must exclude
    # the user club and promote the 5th club as 4th seed.
    ctx3 = b.new_context(viewport={'width': 1280, 'height': 900})
    page = ctx3.new_page()
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    continue_career(page, SAVE)
    excluded_top = page.evaluate("""() => {
      const st = GCC.state;
      const rows = GCC8.read.standings();
      const me = st.userClub.abbr;
      const first = rows[0].club.abbr;
      if (first !== me) {
        const a = st.table[me], c = st.table[first];
        for (const k of ['pts', 'w', 'l', 'nrr'])
          [a[k], c[k]] = [c[k], a[k]];
      }
      st.round = 14;
      st.regularSeasonPosition = 1;
      st.qualifiedTopFour = false;
      st.finals = null;
      delete st.champion;
      GCC8.render();
      return {
        standings: GCC8.read.standings().map(r => r.club.abbr),
        engine: GCC8.read.finalsQualification(),
        hub: GCCSeasonHub.model().postSeason,
      };
    }""")
    assert excluded_top['standings'][0] == 'SIX', excluded_top
    assert excluded_top['engine'] is False, excluded_top
    assert excluded_top['hub']['primaryLabel'] == 'Season Review', \
        excluded_top
    page.wait_for_function(
        "()=>[...document.querySelectorAll('button')].some(x=>"
        "x.offsetParent && /season review/i.test(x.innerText))",
        timeout=15000)
    page.evaluate(
        "()=>[...document.querySelectorAll('button')].find(x=>"
        "x.offsetParent && /season review/i.test(x.innerText)).click()")
    page.wait_for_function("()=>GCC8.ui.view==='review'", timeout=15000)
    review_top = page.evaluate("""() => ({
      view: GCC8.ui.view,
      finalsStage: GCC.state.finals?.stage ?? null,
      finalsTop: GCC.state.finals?.top?.map(c => c.abbr) ?? null,
      champion: GCC.state.champion?.abbr ?? null,
      history: GCC.state.dynasty?.history ?? [],
      finalsApps: GCC.state.dynasty?.manager?.finalsApps ?? null,
    })""")
    assert review_top['view'] == 'review', review_top
    assert review_top['finalsStage'] == 'done' \
        and review_top['champion'], review_top
    assert 'SIX' not in (review_top['finalsTop'] or []), review_top
    assert review_top['finalsTop'] == \
        excluded_top['standings'][1:5], (review_top, excluded_top)
    # Archive finalsApp follows the engine decision, not position:
    # recorded non-qualifier finishing 1st archives no finals app.
    assert review_top['history'], review_top
    assert review_top['history'][-1]['userPosition'] == 1, review_top
    assert review_top['history'][-1]['finals'] is False, review_top

    # Power Surge round 14: re-simulating the round-14 user match
    # refreshes the recorded qualification snapshot (stale false
    # in both places, position 6) against the new ladder.
    ctx4 = b.new_context(viewport={'width': 1280, 'height': 900})
    page = ctx4.new_page()
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    continue_career(page, SAVE)
    surge = page.evaluate("""() => {
      const st = GCC.state, me = st.userClub.abbr;
      const r = st.results.find(
        x => x.round === 14 && (x.home.abbr === me || x.away.abbr === me));
      st.qualifiedTopFour = false;
      st.finals = {qualifiedTopFour: false};
      st.regularSeasonPosition = 6;
      const nr = GCC.resimulatePowerSurge(r, 0, 10, 11);
      return {
        round: nr.round,
        position: st.regularSeasonPosition,
        recorded: st.qualifiedTopFour,
        recordedType: typeof st.qualifiedTopFour,
        finalsRecorded: st.finals?.qualifiedTopFour ?? null,
        engine: GCC8.read.finalsQualification(),
      };
    }""")
    assert surge['round'] == 14, surge
    assert surge['recordedType'] == 'boolean', surge
    assert surge['recorded'] is (surge['position'] <= 4), surge
    assert surge['engine'] is surge['recorded'], surge
    assert surge['finalsRecorded'] is None, surge
    assert not errs, errs
    b.close()
print('phase6_1046 OK', out, live, finished, stale_true, restored,
      entered['view'], entered['finalsStage'])
