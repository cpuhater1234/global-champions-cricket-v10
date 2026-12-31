"""v10.54 deterministic recommended XI ordering regression.

Honours GCC_FILE (relative to the repository root or absolute).
Run against 10.54 to pass; the same test fails on the 10.53 control because
its recommended XI jitters from Math.random on every selection.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
_gcc_file = os.environ.get('GCC_FILE')
GAME = Path(_gcc_file) if _gcc_file else (
    ROOT / 'releases' / 'playable' / 'GCC-Unified-10.54.html')
if not GAME.is_absolute():
    GAME = ROOT / GAME
SAVE = json.loads(
    (ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(encoding='utf-8'))

failures = []
notes = []


def fail(message):
    failures.append(message)


def check_legality(label, result):
    if result['problem'] != '':
        fail(f'{label}: xiProblem={result["problem"]!r}')
    if result['length'] != 11:
        fail(f'{label}: XI length {result["length"]} != 11')
    if result['unique'] != 11:
        fail(f'{label}: XI has duplicate ids ({result["unique"]} unique)')
    if not result['allOnRoster']:
        fail(f'{label}: XI includes a player not on the user roster')
    if not result['noneOut']:
        fail(f'{label}: XI includes an OUT player')
    if result['keeperAvailable'] and not result['hasKeeper']:
        fail(f'{label}: XI has no recognised wicketkeeper')
    if result['bowlingOptions'] < 5 or result['bowlingCover'] < 20:
        fail(f'{label}: bowling legality options={result["bowlingOptions"]} '
             f'cover={result["bowlingCover"]}')
    if not result['battingOrderValid']:
        fail(f'{label}: batting order is not an 11-player permutation of XI')


def select_with(page, random_seed=None, now=None):
    return page.evaluate("""({seed, now}) => {
      const randomBefore=Math.random;
      const nowBefore=Date.now;
      if(seed!==null){
        let state=seed>>>0;
        Math.random=()=>{
          state=(Math.imul(state,1664525)+1013904223)>>>0;
          return state/4294967296;
        };
      }
      if(now!==null) Date.now=()=>now;
      try {
        GCC.selectRecommendedXI();
        const s=GCC.state;
        const xi=[...s.xi];
        const players=xi.map(id=>GCC.byId(id));
        const rosterIds=s.teams[s.userClub.abbr]||[];
        const R=window.GCC_RATINGS;
        const order=[...s.battingOrder];
        const sortedXi=[...xi].sort((a,b)=>a-b).join(',');
        const sortedOrder=[...order].sort((a,b)=>a-b).join(',');
        return {
          xi,
          order,
          problem: window.GCC8?.read?.xiProblem?.() ?? null,
          length: xi.length,
          unique: new Set(xi).size,
          allOnRoster: xi.every(id=>rosterIds.includes(id)&&!!GCC.byId(id)),
          noneOut: players.every(p=>s.dynasty?.injuries?.[p.id]?.status!=='OUT'),
          hasKeeper: players.some(p=>R.isKeeper(p)),
          keeperAvailable: (s.teams[s.userClub.abbr]||[]).map(id=>GCC.byId(id))
            .filter(Boolean).some(p=>R.isKeeper(p) &&
              s.dynasty?.injuries?.[p.id]?.status!=='OUT'),
          bowlingOptions: players.filter(p=>R.bowlingWorkload(p)>0).length,
          bowlingCover: players.reduce((sum,p)=>sum+R.bowlingWorkload(p),0),
          battingOrderValid: order.length===11 &&
            new Set(order).size===11 && sortedOrder===sortedXi,
          state: {
            year: s.year,
            seed: s.seed,
            weatherSeed: s.weatherSeed,
            careerSeed: s.dynasty?.careerModel?.seed,
            club: s.userClub?.abbr,
          },
        };
      } finally {
        Math.random=randomBefore;
        Date.now=nowBefore;
      }
    }""", {'seed': random_seed, 'now': now})


def wait_for_saved(page):
    page.wait_for_function(
        """() => {
          const r=window.GCC8?.read;
          if(r?.savePending && r.savePending()) return false;
          if(r?.saveSucceeded && !r.saveSucceeded()) return false;
          const value=localStorage.getItem('gcc-save-v10')||'';
          if(!value) return false;
          if(window.__xiSaveStable!==value){
            window.__xiSaveStable=value;
            window.__xiSaveStableAt=performance.now();
            return false;
          }
          return performance.now()-window.__xiSaveStableAt>700;
        }""", timeout=15000)


def wait_for_continue(page):
    page.wait_for_function(
        """() => {
          const r=window.GCC8?.read;
          if(r?.storageReady && !r.storageReady()) return false;
          const b=[...document.querySelectorAll('button')].find(x =>
            x.innerText.trim().toLowerCase().startsWith('continue career'));
          return !!b && !b.disabled;
        }""", timeout=15000)


def select_with_fields(page, year, career_seed, weather_seed):
    return page.evaluate("""({year, careerSeed, weatherSeed}) => {
      const s=GCC.state;
      const saved={
        year: s.year,
        weatherSeed: s.weatherSeed,
        careerSeed: s.dynasty?.careerModel?.seed,
      };
      s.year=year;
      s.weatherSeed=weatherSeed;
      if(s.dynasty?.careerModel) s.dynasty.careerModel.seed=careerSeed;
      try {
        GCC.selectRecommendedXI();
        const xi=[...s.xi];
        const players=xi.map(id=>GCC.byId(id));
        const R=window.GCC_RATINGS;
        return {
          xi,
          order:[...s.battingOrder],
          problem: window.GCC8?.read?.xiProblem?.() ?? null,
          length: xi.length,
          unique: new Set(xi).size,
          allOnRoster: xi.every(id=>(s.teams[s.userClub.abbr]||[]).includes(id) &&
            !!GCC.byId(id)),
          noneOut: players.every(p=>
            s.dynasty?.injuries?.[p.id]?.status!=='OUT'),
          hasKeeper: players.some(p=>R.isKeeper(p)),
          keeperAvailable: (s.teams[s.userClub.abbr]||[]).map(id=>GCC.byId(id))
            .filter(Boolean).some(p=>R.isKeeper(p) &&
              s.dynasty?.injuries?.[p.id]?.status!=='OUT'),
          bowlingOptions: players.filter(p=>R.bowlingWorkload(p)>0).length,
          bowlingCover: players.reduce((sum,p)=>sum+R.bowlingWorkload(p),0),
          battingOrderValid: [...s.battingOrder].length===11 &&
            new Set(s.battingOrder).size===11 &&
            [...s.battingOrder].sort((a,b)=>a-b).join(',')===
            [...xi].sort((a,b)=>a-b).join(','),
        };
      } finally {
        s.year=saved.year;
        s.weatherSeed=saved.weatherSeed;
        if(s.dynasty?.careerModel)
          s.dynasty.careerModel.seed=saved.careerSeed;
      }
    }""", {'year': year, 'careerSeed': career_seed,
            'weatherSeed': weather_seed})


with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True, executable_path=os.environ.get('CHROMIUM'),
        args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    try:
        page.goto(GAME.as_uri(), wait_until='domcontentloaded')
        page.evaluate(
            """values => {
              localStorage.clear();
              for (const [k, v] of Object.entries(values))
                if (k !== 'gcc-active-tab') localStorage.setItem(k, v);
            }""", SAVE)
        page.reload(wait_until='domcontentloaded')
        wait_for_continue(page)
        page.get_by_role('button', name='Continue career',
                         exact=True).click()
        page.wait_for_function(
            "() => window.GCC && GCC.state && GCC.state.userClub && "
            "GCC.state.xi && GCC8.ui && GCC8.ui.view !== 'world'",
            timeout=15000)

        # Baseline under one fixed random stream.
        baseline = select_with(page, random_seed=0x12345678)
        check_legality('baseline', baseline)
        notes.append(f'baseline xi={baseline["xi"]} '
                     f'state={baseline["state"]}')

        # Repeated calls under the live/random stream must be identical.
        repeated = page.evaluate("""() => {
          const out=[];
          for(let i=0;i<3;i++){
            GCC.selectRecommendedXI();
            out.push({
              xi:[...GCC.state.xi],
              order:[...GCC.state.battingOrder],
              problem:GCC8.read.xiProblem(),
            });
          }
          return out;
        }""")
        for i, result in enumerate(repeated):
            if result['xi'] != baseline['xi']:
                fail(f'repeated call {i + 1}: XI {result["xi"]} != '
                     f'baseline {baseline["xi"]}')
            if result['order'] != baseline['order']:
                fail(f'repeated call {i + 1}: batting order '
                     f'{result["order"]} != baseline {baseline["order"]}')
            if result['problem'] != '':
                fail(f'repeated call {i + 1}: xiProblem={result["problem"]!r}')

        # Divergent Math.random streams must not affect the selection.
        streams = [1, 0x9e3779b9, 0x0badf00d, 0xffffffff]
        for seed in streams:
            result = select_with(page, random_seed=seed)
            check_legality(f'stream {seed:#x}', result)
            if result['xi'] != baseline['xi']:
                fail(f'Math.random stream {seed:#x}: XI {result["xi"]} != '
                     f'baseline {baseline["xi"]}')
            if result['order'] != baseline['order']:
                fail(f'Math.random stream {seed:#x}: batting order '
                     f'{result["order"]} != baseline {baseline["order"]}')

        # Selection must not depend on Date.now.
        for now in (0, 1700000000000, 2200000000000):
            result = select_with(page, random_seed=0xabcdef01, now=now)
            check_legality(f'Date.now {now}', result)
            if result['xi'] != baseline['xi']:
                fail(f'Date.now {now}: XI {result["xi"]} != '
                     f'baseline {baseline["xi"]}')
            if result['order'] != baseline['order']:
                fail(f'Date.now {now}: batting order {result["order"]} != '
                     f'baseline {baseline["order"]}')

        # Reload: persisted selection and reselecting from the same saved
        # state both match the baseline.
        select_with(page, random_seed=0x12345678)
        wait_for_saved(page)
        page.reload(wait_until='domcontentloaded')
        wait_for_continue(page)
        page.get_by_role('button', name='Continue career',
                         exact=True).click()
        page.wait_for_function(
            "() => window.GCC && GCC.state && GCC.state.userClub && "
            "GCC.state.xi && GCC8.ui && GCC8.ui.view !== 'world'",
            timeout=15000)
        reloaded = page.evaluate(
            """() => ({
              xi:[...GCC.state.xi],
              order:[...GCC.state.battingOrder],
              problem:GCC8.read.xiProblem(),
              state:{
                year:GCC.state.year,
                seed:GCC.state.seed,
                weatherSeed:GCC.state.weatherSeed,
                careerSeed:GCC.state.dynasty?.careerModel?.seed,
                club:GCC.state.userClub?.abbr,
              },
            })""")
        if reloaded['xi'] != baseline['xi']:
            fail(f'reload: saved XI {reloaded["xi"]} != '
                 f'baseline {baseline["xi"]}')
        if reloaded['order'] != baseline['order']:
            fail(f'reload: saved batting order {reloaded["order"]} != '
                 f'baseline {baseline["order"]}')
        if reloaded['problem'] != '':
            fail(f'reload: xiProblem={reloaded["problem"]!r}')
        reselected = select_with(page, random_seed=0x77777777)
        check_legality('after reload', reselected)
        if reselected['xi'] != baseline['xi']:
            fail(f'after reload: XI {reselected["xi"]} != '
                 f'baseline {baseline["xi"]}')
        if reselected['order'] != baseline['order']:
            fail(f'after reload: batting order {reselected["order"]} != '
                 f'baseline {baseline["order"]}')
        if reselected['state'] != baseline['state']:
            fail(f'after reload: saved state differs '
                 f'{reselected["state"]} != {baseline["state"]}')

        # Same state -> same XI; season and career fields can change it.
        state = baseline['state']
        season_results = []
        for year in range(2008, 2019):
            result = select_with_fields(
                page, year, state['careerSeed'], state['weatherSeed'])
            check_legality(f'season {year}', result)
            season_results.append((year, result['xi']))
        season_unique = {tuple(xi) for _, xi in season_results}
        notes.append(f'season variants={len(season_unique)}/'
                     f'{len(season_results)}')
        if len(season_unique) < 2:
            fail('season change never altered the recommended XI: '
                 f'{season_results}')

        career_results = []
        for seed in (state['weatherSeed'], state['weatherSeed'] + 1,
                     state['weatherSeed'] + 12345, 1, 2, 3, 4, 5):
            result = select_with_fields(page, state['year'], seed, seed)
            check_legality(f'career seed {seed}', result)
            career_results.append((seed, result['xi']))
        career_unique = {tuple(xi) for _, xi in career_results}
        notes.append(f'career variants={len(career_unique)}/'
                     f'{len(career_results)}')
        if len(career_unique) < 2:
            fail('career change never altered the recommended XI: '
                 f'{career_results}')

        if errors:
            fail(f'page errors: {errors}')
    except Exception as error:
        fail(f'flow failed: {error}')
    finally:
        page.close()
        browser.close()

if failures:
    print('xi_determinism_1054 FAIL')
    for failure in failures:
        print(' -', failure)
    for note in notes:
        print('NOTE', note)
    raise SystemExit(1)
print('xi_determinism_1054 OK')
for note in notes:
    print('NOTE', note)
