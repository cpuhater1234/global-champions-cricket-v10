"""v10.55 Emergency WK label regression on the Playing XI screen.

Fixture: tests/fixtures/sav.json (SIX, no recognised keeper).
- Natural-keeper path: if the squad has a recognised keeper, open Playing XI
  and check "WK in XI" is visible and "Emergency WK" is absent. The saved
  fixture has no recognised keeper, so this path is reported not exercised.
- Emergency path: convert WK-BAT roles to BAT and lower keeping >= 65 to 20,
  confirm GCC8.read.emergencyKeeper() is non-null and xiProblem() stays clear,
  then assert the visible KEEPER rail shows "Emergency WK" with the
  " · keeping N" suffix and never "Emergency keeper".
- At 320x844 assert the element containing "Emergency WK" is not horizontally
  clipped and stays within the viewport. SAVE_SHOTS=1 writes a screenshot to
  docs/visual-10.55/.
- Assert zero page errors.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
_gcc_file = os.environ.get('GCC_FILE')
GAME = Path(_gcc_file) if _gcc_file else (
    ROOT / 'releases' / 'playable' / 'GCC-Unified-10.55.html')
if not GAME.is_absolute():
    GAME = ROOT / GAME
SAVE = json.loads(
    (ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(encoding='utf-8'))
SHOTS = ROOT / 'docs' / 'visual-10.55'
SAVE_SHOTS = os.environ.get('SAVE_SHOTS') == '1'
SHOT_PREFIX = os.environ.get('SHOT_PREFIX', 'after')

FIND_VISIBLE_JS = r"""
(needle) => {
  const host = document.querySelector('#gcc-playing-xi');
  const sr = host && host.shadowRoot;
  if (!sr) return {error: 'no #gcc-playing-xi shadowRoot'};
  const text = sr.textContent || '';
  const isVisible = el => {
    if (!el || !el.checkVisibility) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' ||
        cs.visibility === 'collapse') return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && el.checkVisibility();
  };
  const walker = document.createTreeWalker(sr, NodeFilter.SHOW_TEXT);
  let node;
  let found = null;
  while ((node = walker.nextNode())) {
    if (!(node.nodeValue || '').includes(needle)) continue;
    const el = node.parentElement;
    if (!el || !isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const range = document.createRange();
    range.selectNodeContents(el);
    const rects = [...range.getClientRects()].map(x => ({
      left: x.left, right: x.right, top: x.top, bottom: x.bottom,
      width: x.width, height: x.height,
    }));
    const ancestors = [];
    let cur = el.parentElement;
    while (cur) {
      const cr = cur.getBoundingClientRect();
      const ccs = getComputedStyle(cur);
      ancestors.push({
        tag: cur.tagName, className: String(cur.className || ''),
        left: cr.left, right: cr.right,
        clientWidth: cur.clientWidth, scrollWidth: cur.scrollWidth,
        overflowX: ccs.overflowX,
      });
      if (cur.id === 'gcc-playing-xi') break;
      cur = cur.parentElement;
    }
    found = {
      tag: el.tagName,
      className: String(el.className || ''),
      text: (el.textContent || '').trim(),
      rect: {
        left: r.left, right: r.right, top: r.top, bottom: r.bottom,
        width: r.width, height: r.height,
      },
      scrollWidth: el.scrollWidth,
      clientWidth: el.clientWidth,
      scrollHeight: el.scrollHeight,
      clientHeight: el.clientHeight,
      whiteSpace: cs.whiteSpace,
      overflow: cs.overflow,
      overflowX: cs.overflowX,
      rangeRects: rects,
      ancestors,
    };
    break;
  }
  return {
    text,
    found,
    innerWidth: window.innerWidth,
    docScrollWidth: document.documentElement.scrollWidth,
  };
}
"""

RAIL_TEXT_JS = r"""
() => {
  const sr = document.querySelector('#gcc-playing-xi')?.shadowRoot;
  if (!sr) return null;
  const row = [...sr.querySelectorAll('div[role=listitem]')]
    .find(d => (d.textContent || '').trim().startsWith('KEEPER'));
  return row ? ((row.innerText || row.textContent || '')
    .replace(/\s+/g, ' ').trim()) : null;
}
"""


def wait_for_playing_xi(page):
    page.wait_for_function(
        """() => {
          const h = document.querySelector('#gcc-playing-xi');
          return !!(h && h.shadowRoot);
        }""", timeout=15000)


def open_playing_xi(page):
    page.evaluate("() => GCC8.dispatch('editXI')")
    wait_for_playing_xi(page)
    page.wait_for_timeout(350)


def maybe_shot(page, name):
    if not SAVE_SHOTS:
        return None
    SHOTS.mkdir(parents=True, exist_ok=True)
    path = SHOTS / name
    page.screenshot(path=str(path), type='png')
    return str(path)


failures = []

# Fallback wording for keeper-check-unavailable and no-keeper stays unchanged.
_html = GAME.read_text(encoding='utf-8')
assert _html.count(
    "emergency ? `Emergency WK · keeping ${emergency.keeping}` : "
    "recognisedKeeper == null ? 'Keeper check unavailable' : 'No keeper'"
) == 1, 'keeperLabel fallback strings changed'
assert _html.count(
    "<span>KEEPER</span><strong>${rail.keeperName ? (rail.keeperLabel && "
    "rail.keeperLabel.startsWith('Emergency WK') ? "
    "`${esc(rail.keeperName)} · ${esc(rail.keeperLabel)}` : "
    "esc(rail.keeperName)) : esc(rail.keeperLabel || 'No keeper')}</strong>"
) == 1, 'KEEPER rail fallback renderer changed'
print('REPORT fallback strings unchanged: Keeper check unavailable / No keeper')

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True, executable_path=os.environ.get('CHROMIUM'),
        args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 320, 'height': 844})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    shot_path = None
    try:
        page.goto(GAME.as_uri(), wait_until='domcontentloaded')
        page.evaluate(
            """values => { localStorage.clear();
              for (const [k, v] of Object.entries(values))
                if (k !== 'gcc-active-tab') localStorage.setItem(k, v);
            }""", SAVE)
        page.reload(wait_until='domcontentloaded')
        expect(page.get_by_role('button', name='Continue career',
                                exact=True)).to_be_visible()
        page.get_by_role('button', name='Continue career',
                         exact=True).click()
        page.wait_for_function("() => GCC8.ui.view === 'season'")

        # b. Natural-keeper path.
        natural = page.evaluate("""() => {
          const s = GCC.state, R = GCC_RATINGS;
          const ids = s.teams[s.userClub.abbr] || [];
          const keepers = ids.map(id => GCC.byId(id))
            .filter(p => p && R.isKeeper(p));
          const xiKeeper = (s.xi || []).map(id => GCC.byId(id))
            .some(p => p && R.isKeeper(p));
          return {
            count: keepers.length,
            ids: keepers.map(p => p.id),
            names: keepers.map(p => p.name),
            xiKeeper,
          };
        }""")
        if natural['count'] == 0:
            print('REPORT natural-keeper path not exercised: '
                  'fixture squad has no recognised keeper')
        else:
            print('REPORT natural keeper candidates:', natural)
            if not natural['xiKeeper']:
                page.evaluate("""() => {
                  const s = GCC.state, R = GCC_RATINGS;
                  GCC.selectRecommendedXI();
                  let has = (s.xi || []).map(id => GCC.byId(id))
                    .some(p => p && R.isKeeper(p));
                  if (!has) {
                    const ids = s.teams[s.userClub.abbr] || [];
                    const keeper = ids.map(id => GCC.byId(id))
                      .find(p => p && R.isKeeper(p));
                    const idx = s.xi.findIndex(id => {
                      const p = GCC.byId(id);
                      return p && !R.isKeeper(p);
                    });
                    if (keeper && idx >= 0) s.xi[idx] = keeper.id;
                  }
                }""")
            if page.evaluate("() => GCC8.ui.view") != 'team':
                open_playing_xi(page)
            page.wait_for_timeout(300)
            natural_name = page.evaluate("""() => {
              const s = GCC.state, R = GCC_RATINGS;
              const keeper = (s.xi || []).map(id => GCC.byId(id))
                .find(p => p && R.isKeeper(p));
              return keeper ? keeper.name : null;
            }""")
            natural_rail = page.evaluate(RAIL_TEXT_JS)
            natural_ui = page.evaluate(FIND_VISIBLE_JS, natural_name or '')
            text = natural_ui.get('text', '')
            ok = bool(natural_name) and bool(natural_ui.get('found')) and \
                natural_name in text and \
                natural_rail == f'KEEPER {natural_name}' and \
                'Emergency WK' not in text and \
                'Emergency keeper' not in text and \
                'Emergency WK' not in natural_rail and \
                ' · keeping ' not in natural_rail
            if not ok:
                failures.append(
                    'natural-keeper path name-only assertion failed: '
                    f'name={natural_name!r}, rail={natural_rail!r}, '
                    f'found={bool(natural_ui.get("found"))}, '
                    f'hasEmergencyWK={"Emergency WK" in text}')
                print('REPORT natural-keeper path FAILED:', natural_ui)
            else:
                print('REPORT natural-keeper path OK:', natural_rail)

        # c. Force emergency path without breaking bowling rules.
        mutation = page.evaluate("""() => {
          const s = GCC.state, R = GCC_RATINGS;
          const ids = s.teams[s.userClub.abbr] || [];
          const squad = ids.map(id => GCC.byId(id)).filter(Boolean);
          let wkRolesConverted = 0;
          let keepingLowered = 0;
          for (const p of squad) {
            if (p.role === 'WK-BAT') { p.role = 'BAT'; wkRolesConverted++; }
            if (Number(p.keeping || 0) >= 65) {
              p.keeping = 20; keepingLowered++;
            }
          }
          let emergency = GCC8.read.emergencyKeeper();
          let xiHasKeeper = (s.xi || []).map(id => GCC.byId(id))
            .some(p => p && R.isKeeper(p));
          let reselected = false;
          if (!emergency && xiHasKeeper) {
            GCC.selectRecommendedXI();
            reselected = true;
            emergency = GCC8.read.emergencyKeeper();
            xiHasKeeper = (s.xi || []).map(id => GCC.byId(id))
              .some(p => p && R.isKeeper(p));
          }
          if (!emergency && xiHasKeeper) {
            GCC.selectRecommendedXI();
            reselected = true;
            emergency = GCC8.read.emergencyKeeper();
          }
          return {
            wkRolesConverted,
            keepingLowered,
            xiHasKeeper,
            reselected,
            emergency,
            xiProblem: GCC8.read.xiProblem(),
          };
        }""")
        print('REPORT emergency mutation:', json.dumps(mutation))
        if mutation['emergency'] is None:
            failures.append(
                'emergencyKeeper() still null after mutation; '
                f'xiProblem={mutation["xiProblem"]!r}')
        if mutation['xiProblem']:
            failures.append(
                'mutated squad broke XI rules: '
                f'xiProblem={mutation["xiProblem"]!r}')

        # d. Re-open Playing XI and assert visible Emergency WK label.
        if page.evaluate("() => GCC8.ui.view") == 'team':
            page.evaluate("() => GCC8.render(true)")
            page.wait_for_timeout(250)
        if not page.evaluate(
                "() => !!document.querySelector('#gcc-playing-xi')?.shadowRoot"):
            open_playing_xi(page)
        page.wait_for_function(
            """() => {
              const sr = document.querySelector('#gcc-playing-xi')?.shadowRoot;
              return !!(sr && (sr.textContent || '').includes('Emergency WK'));
            }""", timeout=10000)
        page.wait_for_timeout(300)
        rail_text = page.evaluate(RAIL_TEXT_JS)
        print('REPORT rendered KEEPER rail text:', rail_text)
        emergency_name = (mutation.get('emergency') or {}).get('name')
        emergency_ui = page.evaluate(FIND_VISIBLE_JS, 'Emergency WK')
        text = emergency_ui.get('text', '')
        found = emergency_ui.get('found')
        if not found:
            failures.append(
                'visible element containing "Emergency WK" not found; '
                f'rail={rail_text!r}')
        else:
            import re
            if not emergency_name or emergency_name not in found['text']:
                failures.append(
                    'Emergency WK visible element missing keeper name: '
                    f'name={emergency_name!r}, text={found["text"]!r}')
            if not re.search(
                    re.escape(emergency_name or '') +
                    r' · Emergency WK · keeping \d+', found['text']):
                failures.append(
                    'Emergency WK visible text missing name or '
                    f'" · keeping N" suffix: {found["text"]!r}')
            if not rail_text or not rail_text.startswith(
                    f'KEEPER {emergency_name} · Emergency WK · keeping '):
                failures.append(
                    'KEEPER rail missing name + Emergency WK + keeping: '
                    f'{rail_text!r}')
            print('REPORT visible Emergency WK element:',
                  json.dumps({'tag': found['tag'],
                              'className': found['className'],
                              'text': found['text'],
                              'rect': found['rect'],
                              'rangeRects': found['rangeRects'],
                              'scrollWidth': found['scrollWidth'],
                              'clientWidth': found['clientWidth']}))
        if 'Emergency keeper' in text:
            failures.append('Emergency keeper text still present in shadow DOM')
        if rail_text and 'Emergency keeper' in rail_text:
            failures.append(f'Emergency keeper still in KEEPER rail {rail_text!r}')
        if rail_text and not rail_text.startswith('KEEPER '):
            failures.append(f'unexpected KEEPER rail {rail_text!r}')

        # e. At 320x844 assert no horizontal clipping and viewport bounds.
        if found:
            viewport = emergency_ui['innerWidth']
            if viewport != 320:
                failures.append(f'viewport width {viewport} != 320')
            if emergency_ui['docScrollWidth'] > viewport:
                failures.append(
                    f'page horizontal overflow {emergency_ui["docScrollWidth"]} '
                    f'> {viewport}')
            rect = found['rect']
            if rect['left'] < -0.5 or rect['right'] > viewport + 0.5:
                failures.append(
                    f'Emergency WK element outside viewport horizontally: '
                    f'left={rect["left"]}, right={rect["right"]}, '
                    f'viewport={viewport}')
            if found['scrollWidth'] > found['clientWidth'] + 1:
                failures.append(
                    f'Emergency WK element clipped: scrollWidth='
                    f'{found["scrollWidth"]} > clientWidth='
                    f'{found["clientWidth"]}')
            for i, rr in enumerate(found['rangeRects']):
                if rr['left'] < -0.5 or rr['right'] > viewport + 0.5:
                    failures.append(
                        f'Emergency WK line {i} outside viewport: '
                        f'left={rr["left"]}, right={rr["right"]}')
                if rr['left'] < rect['left'] - 1 or \
                        rr['right'] > rect['right'] + 1:
                    failures.append(
                        f'Emergency WK line {i} clipped outside element rect: '
                        f'{rr} vs {rect}')
            for anc in found['ancestors']:
                if anc['overflowX'] in ('hidden', 'clip', 'auto', 'scroll'):
                    if anc['scrollWidth'] > anc['clientWidth'] + 1:
                        failures.append(
                            f'Emergency WK clipped by ancestor '
                            f'{anc["tag"]}.{anc["className"]}: '
                            f'scrollWidth={anc["scrollWidth"]} > '
                            f'clientWidth={anc["clientWidth"]}')
            print('REPORT 320px bounds:', json.dumps({
                'viewport': viewport,
                'rect': rect,
                'lineCount': len(found['rangeRects']),
                'scrollWidth': found['scrollWidth'],
                'clientWidth': found['clientWidth'],
                'docScrollWidth': emergency_ui['docScrollWidth'],
            }))
            shot_path = maybe_shot(
                page, f'emergency-wk-{SHOT_PREFIX}-320x844.png')
            if shot_path:
                print('REPORT screenshot:', shot_path)

        # f. Zero page errors.
        if errors:
            failures.append(f'page errors: {errors}')
        print('REPORT page errors:', len(errors))
    except Exception as error:
        failures.append(f'flow failed: {error}')
    finally:
        page.close()
        browser.close()

if failures:
    print('visual_1055 FAIL')
    for failure in failures:
        print(' -', failure)
    raise SystemExit(1)
print('visual_1055 OK')
