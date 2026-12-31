"""v10.52 stats/leaders header contrast + toast tap-through regressions.

Widths 320/360/390/393/412/430/1280, saved-career fixture:
- Stats (My Players) and League Leaders tables present with visible
  ECON header + data cells (non-vacuous).
- Every visible thead th: computed colour vs background contrast >= 7:1
  (was ~2.4:1 slate-on-navy), cyan 2px bottom border.
- No page horizontal overflow; tables fit wrapper (scrollWidth check).
- #toast computed pointer-events is 'none' and a real mouse click at the
  visible toast's centre reaches a probe button underneath it.
- Optional SAVE_SHOTS=1 writes JPG screenshots to docs/visual-10.52/.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.52.html'
SAVE = json.loads((ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(encoding='utf-8'))
SHOTS = ROOT / 'docs' / 'visual-10.52'
WIDTHS = (320, 360, 390, 393, 412, 430, 1280)

MEASURE_JS = r"""
() => {
  const lum = rgb => {
    const [r, g, b] = rgb.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number)
      .map(v => { v /= 255; return v <= 0.03928 ? v / 12.92
        : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const tables = [...document.querySelectorAll('table')]
    .filter(t => t.checkVisibility());
  const ths = tables.flatMap(t => [...t.querySelectorAll('thead th')]
    .filter(th => th.checkVisibility())
    .map(th => {
      const cs = getComputedStyle(th);
      const l1 = lum(cs.color), l2 = lum(cs.backgroundColor);
      return {text: th.innerText.trim(), color: cs.color,
        bg: cs.backgroundColor,
        contrast: (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05),
        borderBottom: cs.borderBottomWidth + ' ' + cs.borderBottomColor};
    }));
  const headers = tables.flatMap(t => [...t.querySelectorAll('thead th')]
    .filter(th => th.checkVisibility())
    .map(th => th.innerText.trim().toUpperCase()));
  const econCells = tables.reduce((n, t) => {
    const idx = [...t.querySelectorAll('thead th')]
      .findIndex(th => th.innerText.trim().toUpperCase() === 'ECON');
    if (idx < 0) return n;
    return n + [...t.querySelectorAll('tbody tr')]
      .filter(tr => tr.children[idx] && tr.children[idx].checkVisibility())
      .length;
  }, 0);
  const econGeom = tables.flatMap(t => {
    const ths = [...t.querySelectorAll('thead th')];
    const idx = ths.findIndex(th => th.innerText.trim().toUpperCase() === 'ECON');
    if (idx < 0) return [];
    const cells = [ths[idx], ...[...t.querySelectorAll('tbody tr')]
      .map(tr => tr.children[idx]).filter(Boolean)];
    const wrap = t.parentElement.getBoundingClientRect();
    return cells.map(c => {
      const r = c.getBoundingClientRect();
      const range = document.createRange(); range.selectNodeContents(c);
      const tr = range.getBoundingClientRect();
      return {text: c.innerText.trim(), left: r.left, right: r.right,
        textLeft: tr.left, textRight: tr.right, vw: window.innerWidth,
        wrapLeft: wrap.left, wrapRight: wrap.right,
        stressMutated: t.dataset.stressMutated === '1'};
    });
  });
  const toast = document.getElementById('toast');
  const fontSizes = tables.flatMap(t =>
    [...t.querySelectorAll('th, td, td button')]
      .filter(el => el.checkVisibility())
      .map(el => parseFloat(getComputedStyle(el).fontSize)));
  return {
    tableCount: tables.length, headers, econCells, econGeom, ths,
    minFontSize: fontSizes.length ? Math.min(...fontSizes) : null,
    overflow: document.documentElement.scrollWidth > window.innerWidth,
    tableOverflow: tables.map(t => t.scrollWidth - t.clientWidth),
    toastPointerEvents: toast ? getComputedStyle(toast).pointerEvents : null,
  };
}
"""


def click(page, label):
    ok = page.evaluate(
        """t => { const b = [...document.querySelectorAll('button')]
          .find(x => x.checkVisibility() &&
            x.innerText.trim().toLowerCase() === t);
          if (!b) return false; b.click(); return true; }""", label)
    page.wait_for_timeout(450)
    return ok


failures = []
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True,
                                executable_path=os.environ.get('CHROMIUM'),
                                args=['--no-sandbox'])
    for width in WIDTHS:
        page = browser.new_page(viewport={'width': width, 'height': 844})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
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
            page.evaluate(
                """() => { const m = document.querySelector(
                    '[class*=_hudMenuToggle_]');
                  const nav = [...document.querySelectorAll('button')].some(
                    b => b.checkVisibility() &&
                      b.innerText.trim() === 'STATS');
                  if (m && !nav) m.click(); }""")
            page.wait_for_timeout(250)
            assert click(page, 'stats'), (width, 'Stats nav missing')
            for screen, label in (('my-players', 'my players'),
                                  ('leaders', 'league leaders')):
                assert click(page, label), (width, label)
                page.evaluate('() => window.scrollTo(0, 0)')
                if os.environ.get('SAVE_SHOTS') == '1':
                    SHOTS.mkdir(parents=True, exist_ok=True)
                    page.screenshot(
                        path=str(SHOTS / f'{screen}-{width}x844.jpg'),
                        type='jpeg', quality=85)
                data = page.evaluate(MEASURE_JS)
                tag = f'{width} {screen}'
                if not data['tableCount']:
                    failures.append(f'{tag}: no visible tables')
                if 'ECON' not in data['headers'] or not data['econCells']:
                    failures.append(
                        f'{tag}: ECON header/cells missing {data["headers"]}')
                for g in data['econGeom']:
                    if (g['textLeft'] < g['left'] - 0.5 or
                            g['textRight'] > g['right'] - 3 or
                            g['right'] > g['vw'] or
                            g['right'] > g['wrapRight'] + 0.5 or
                            g['textRight'] > g['wrapRight'] - 3):
                        failures.append(f'{tag}: ECON clipped {g}')
                    # Phone tables reserve real slack so wider fonts in
                    # other environments cannot push ECON over the edge.
                    if width <= 520 and g['wrapRight'] - g['right'] < 8:
                        failures.append(
                            f'{tag}: ECON slack '
                            f'{g["wrapRight"] - g["right"]:.1f}px < 8 {g}')
                if data['overflow']:
                    failures.append(f'{tag}: page horizontal overflow')
                if any(d > 1 for d in data['tableOverflow']):
                    failures.append(
                        f'{tag}: table overflow {data["tableOverflow"]}')
                for th in data['ths']:
                    if th['contrast'] < 7:
                        failures.append(
                            f'{tag}: th {th["text"]!r} contrast '
                            f'{th["contrast"]:.2f} < 7 ({th["color"]} on '
                            f'{th["bg"]})')
                    if th['borderBottom'] != '2px rgb(62, 198, 224)':
                        failures.append(
                            f'{tag}: th {th["text"]!r} border '
                            f'{th["borderBottom"]}')
                if data['minFontSize'] is None or data['minFontSize'] < 11:
                    failures.append(
                        f'{tag}: table font {data["minFontSize"]}px < 11px floor')
                if data['toastPointerEvents'] != 'none':
                    failures.append(
                        f'{tag}: toast pointer-events '
                        f'{data["toastPointerEvents"]!r} != none')
            if width == 320:
                # Stress: wider (monospace) fonts + long names, the
                # combination that overran ECON in CodeRabbit Verify.
                for screen, label in (('my-players', 'my players'),
                                      ('leaders', 'league leaders')):
                    assert click(page, label), (width, label)
                    # Mutate only the visible table(s) that MEASURE_JS
                    # will measure: a document-wide selector can hit a
                    # hidden table left in the DOM by the other screen,
                    # leaving the measured table unstressed. Tag each
                    # mutated table so geometry can prove same-table.
                    mutated = page.evaluate(
                        """() => { if (!document.getElementById(
                              'stress-mono')) {
                            const st = document.createElement('style');
                            st.id = 'stress-mono';
                            st.textContent = 'table[class*="_table_"],' +
                              'table[class*="_table_"] th,' +
                              'table[class*="_table_"] td,' +
                              'table[class*="_table_"] td button' +
                              '{font-family:monospace!important}';
                            document.head.appendChild(st); }
                          document.querySelectorAll('table').forEach(
                            t => delete t.dataset.stressMutated);
                          let n = 0;
                          [...document.querySelectorAll('table')]
                            .filter(t => t.checkVisibility())
                            .forEach(t => {
                              const btns = [...t.querySelectorAll(
                                'tbody td button')]
                                .filter(el => el.checkVisibility());
                              btns.slice(0, 3).forEach(el => {
                                el.textContent =
                                  'Northamptonshire Steelbacks Longname';
                                n++; });
                              if (btns.length)
                                t.dataset.stressMutated = '1'; });
                          return n; }""")
                    page.wait_for_timeout(100)
                    data = page.evaluate(MEASURE_JS)
                    tag = f'{width} {screen} stress'
                    if not mutated:
                        failures.append(f'{tag}: no visible name buttons mutated')
                    if not data['econGeom']:
                        failures.append(f'{tag}: no ECON geometry')
                    if any(not g['stressMutated']
                           for g in data['econGeom']):
                        failures.append(
                            f'{tag}: measured table was not the mutated '
                            f'table {data["econGeom"]}')
                    for g in data['econGeom']:
                        if g['wrapRight'] - g['right'] < 8:
                            failures.append(
                                f'{tag}: ECON slack '
                                f'{g["wrapRight"] - g["right"]:.1f}px < 8 {g}')
            # Real pointer click-through: show toast, place probe under its
            # centre, click with mouse; probe must receive it.
            page.evaluate("""() => { GCC.toast('Tap-through probe');
              const t = document.getElementById('toast');
              const r = t.getBoundingClientRect();
              const b = document.createElement('button');
              b.id = 'toast-probe'; b.textContent = 'probe';
              b.style.cssText = 'position:fixed;z-index:2147483646;' +
                `left:${r.left}px;top:${r.top}px;width:${r.width}px;` +
                `height:${r.height}px;opacity:0.01`;
              b.onclick = () => { window.__toastProbeClicked = true; };
              document.body.appendChild(b); }""")
            expect(page.locator('#toast')).to_be_visible()
            box = page.locator('#toast').bounding_box()
            assert box and box['width'] > 0 and box['height'] > 0, (width, 'toast box')
            page.mouse.click(box['x'] + box['width'] / 2,
                             box['y'] + box['height'] / 2)
            if not page.evaluate('() => !!window.__toastProbeClicked'):
                failures.append(f'{width}: toast blocked real pointer click')
            if errors:
                failures.append(f'{width} page errors: {errors}')
        except Exception as error:
            failures.append(f'{width} flow failed: {error}')
        finally:
            page.close()
    browser.close()

if failures:
    print('visual_1052 FAIL')
    for failure in failures:
        print(' -', failure)
    raise SystemExit(1)
print(f'visual_1052 OK widths={WIDTHS}')
