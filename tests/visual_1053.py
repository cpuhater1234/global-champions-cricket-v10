"""v10.53 phone table full-width fill + ECON slack regressions.

Widths 320/360/390/393/412/430/1280, saved-career fixture:
- Ladder, Stats/My Players and Stats/League Leaders expose visible tables
  matching `table[class*="_table_15pg0_7"]` (non-vacuous).
- At <=520px each matched table is display:table and fills its wrapper's
  content box: table width equals the wrapper content width, table and
  wrapper do not overflow, table.scrollWidth <= table.clientWidth, and every
  measured row's last visible cell is within 2px of the wrapper content-box
  right edge. Last-column cells get 8px right padding.
- Header text contrast >=7:1 and bottom border is 2px solid cyan
  (rgb(62, 198, 224)); the border colour is checked as well as width.
- At 320px, with monospace fonts and long names applied to each visible
  table's own name buttons, every ECON header and data cell (Range bounds)
  has >=8px text slack, stays contained in the stressed table, and the
  measured ECON table itself is marked as mutated.
- #toast computed pointer-events is 'none' and a real mouse click at the
  visible toast's centre reaches a probe button directly underneath it.
- Optional SAVE_SHOTS=1 writes PNG screenshots to docs/visual-10.53/ named
  <screen>-<SHOT_PREFIX>-<width>x844.png (SHOT_PREFIX defaults to "after").
"""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
_gcc_file = os.environ.get('GCC_FILE')
GAME = Path(_gcc_file) if _gcc_file else (
    ROOT / 'releases' / 'playable' / 'GCC-Unified-10.53.html')
if not GAME.is_absolute():
    GAME = ROOT / GAME
SAVE = json.loads(
    (ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(encoding='utf-8'))
SHOTS = ROOT / 'docs' / 'visual-10.53'
SAVE_SHOTS = os.environ.get('SAVE_SHOTS') == '1'
SHOT_PREFIX = os.environ.get('SHOT_PREFIX', 'after')
WIDTHS = (320, 360, 390, 393, 412, 430, 1280)
CYAN = 'rgb(62, 198, 224)'

MEASURE_JS = r"""
() => {
  const visible = el => el && el.checkVisibility() &&
    getComputedStyle(el).display !== 'none';
  const lum = rgb => {
    const [r, g, b] = rgb.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number)
      .map(v => { v /= 255; return v <= 0.03928 ? v / 12.92
        : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const allMatched = [...document.querySelectorAll(
    'table[class*="_table_15pg0_7"]')];
  const matched = allMatched.filter(visible);
  const allVisibleTables = [...document.querySelectorAll('table')]
    .filter(visible);
  const tables = matched.map(t => {
    const wrapper = t.parentElement;
    const wRect = wrapper.getBoundingClientRect();
    const wCs = getComputedStyle(wrapper);
    const contentLeft = wRect.left + wrapper.clientLeft +
      parseFloat(wCs.paddingLeft);
    const contentRight = wRect.left + wrapper.clientLeft +
      wrapper.clientWidth - parseFloat(wCs.paddingRight);
    const contentWidth = contentRight - contentLeft;
    const rect = t.getBoundingClientRect();
    const cs = getComputedStyle(t);
    const ths = [...t.querySelectorAll('thead th')].filter(visible);
    const headers = ths.map(th => th.innerText.trim().toUpperCase());
    const rows = [...t.querySelectorAll('tbody tr')].filter(visible);
    const rowFill = rows.map(row => {
      const cells = [...row.children].filter(visible);
      const lastCell = cells[cells.length - 1];
      const lr = lastCell ? lastCell.getBoundingClientRect() : null;
      return {
        text: row.innerText.trim().slice(0, 40),
        lastCellText: lastCell ?
          lastCell.innerText.trim().slice(0, 20) : null,
        lastCellRight: lr ? lr.right : null,
      };
    });
    const cells = [...t.querySelectorAll('th, td')].filter(visible);
    const cellsOutsideContent = cells.filter(cell => {
      const r = cell.getBoundingClientRect();
      return r.left < contentLeft - 1 || r.right > contentRight + 1;
    }).map(cell => {
      const r = cell.getBoundingClientRect();
      return {
        text: cell.innerText.trim().slice(0, 30),
        left: r.left, right: r.right,
      };
    }).slice(0, 8);
    const thDetails = ths.map(th => {
      const thCs = getComputedStyle(th);
      const l1 = lum(thCs.color), l2 = lum(thCs.backgroundColor);
      return {
        text: th.innerText.trim(),
        color: thCs.color,
        background: thCs.backgroundColor,
        contrast: (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05),
        borderBottomWidth: thCs.borderBottomWidth,
        borderBottomStyle: thCs.borderBottomStyle,
        borderBottomColor: thCs.borderBottomColor,
      };
    });
    const firstTh = t.querySelector('thead th');
    const firstTd = t.querySelector('tbody td');
    const lastTh = ths[ths.length - 1];
    const firstRowCells = rows.length ?
      [...rows[0].children].filter(visible) : [];
    const lastBodyCell = firstRowCells[firstRowCells.length - 1];
    const fontSizes = [...t.querySelectorAll('*')]
      .filter(visible)
      .map(el => parseFloat(getComputedStyle(el).fontSize));
    const econIdx = headers.indexOf('ECON');
    let econ = null;
    if (econIdx >= 0) {
      const econCells = [ths[econIdx], ...rows.map(row =>
        row.children[econIdx]).filter(visible)];
      econ = econCells.map(cell => {
        const r = cell.getBoundingClientRect();
        const range = document.createRange();
        range.selectNodeContents(cell);
        const rr = range.getBoundingClientRect();
        const cellCs = getComputedStyle(cell);
        return {
          tag: cell.tagName,
          text: cell.innerText.trim(),
          cellLeft: r.left,
          cellRight: r.right,
          cellWidth: r.width,
          scrollWidth: cell.scrollWidth,
          clientWidth: cell.clientWidth,
          paddingRight: cellCs.paddingRight,
          textLeft: rr.left,
          textRight: rr.right,
          textSlackToCell: r.right - rr.right,
          textSlackToWrap: contentRight - rr.right,
          contained: rr.left >= r.left - 0.5 &&
            rr.right <= r.right + 0.5,
        };
      });
    }
    return {
      stressMutated: t.dataset.stressMutated === '1',
      headers,
      thDetails,
      display: cs.display,
      width: rect.width,
      computedWidth: parseFloat(cs.width),
      scrollWidth: t.scrollWidth,
      clientWidth: t.clientWidth,
      wrapper: {
        tag: wrapper.tagName,
        className: wrapper.className,
        contentLeft,
        contentRight,
        contentWidth,
        scrollWidth: wrapper.scrollWidth,
        clientWidth: wrapper.clientWidth,
      },
      rowCount: rows.length,
      rowFill,
      cellsOutsideContent,
      firstThMinWidth: firstTh ? getComputedStyle(firstTh).minWidth : null,
      firstTdMinWidth: firstTd ? getComputedStyle(firstTd).minWidth : null,
      lastThPaddingRight: lastTh ?
        getComputedStyle(lastTh).paddingRight : null,
      lastCellPaddingRight: lastBodyCell ?
        getComputedStyle(lastBodyCell).paddingRight : null,
      minFontSize: fontSizes.length ? Math.min(...fontSizes) : null,
      econ,
    };
  });
  return {
    matchedSelectorCount: allMatched.length,
    matchedVisibleCount: matched.length,
    visibleTableCount: allVisibleTables.length,
    rootScrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    tables,
  };
}
"""

STRESS_JS = r"""
() => {
  if (!document.getElementById('stress-mono')) {
    const st = document.createElement('style');
    st.id = 'stress-mono';
    st.textContent = 'table[class*="_table_15pg0_7"],' +
      'table[class*="_table_15pg0_7"] th,' +
      'table[class*="_table_15pg0_7"] td,' +
      'table[class*="_table_15pg0_7"] td button' +
      '{font-family:monospace!important}';
    document.head.appendChild(st);
  }
  document.querySelectorAll('table').forEach(t =>
    delete t.dataset.stressMutated);
  let mutatedTables = 0;
  let mutatedButtons = 0;
  [...document.querySelectorAll('table[class*="_table_15pg0_7"]')]
    .filter(t => t.checkVisibility())
    .forEach(t => {
      const buttons = [...t.querySelectorAll('tbody td button')]
        .filter(el => el.checkVisibility());
      buttons.slice(0, 3).forEach(el => {
        el.textContent = 'Northamptonshire Steelbacks Longname';
        mutatedButtons++;
      });
      if (buttons.length) {
        t.dataset.stressMutated = '1';
        mutatedTables++;
      }
    });
  return {mutatedTables, mutatedButtons};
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


def open_menu(page):
    page.evaluate(
        """() => { const m = document.querySelector(
            '[class*=_hudMenuToggle_]');
          const nav = [...document.querySelectorAll('button')].some(
            b => b.checkVisibility() &&
              ['FIXTURES', 'LADDER', 'STATS'].includes(b.innerText.trim()));
          if (m && !nav) m.click(); }""")
    page.wait_for_timeout(250)


def maybe_shot(page, name):
    if not SAVE_SHOTS:
        return
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / name), type='png')


def validate_tables(data, width, screen, failures):
    tag = f'{width} {screen}'
    if data['matchedSelectorCount'] <= 0 or data['matchedVisibleCount'] <= 0:
        failures.append(
            f'{tag}: no visible matched tables '
            f'(selector={data["matchedSelectorCount"]}, '
            f'visible={data["matchedVisibleCount"]})')
        return
    if data['matchedVisibleCount'] != data['visibleTableCount']:
        failures.append(
            f'{tag}: visible tables not all matched '
            f'{data["matchedVisibleCount"]}/{data["visibleTableCount"]}')
    if data['rootScrollWidth'] > data['innerWidth']:
        failures.append(
            f'{tag}: page horizontal overflow '
            f'{data["rootScrollWidth"]} > {data["innerWidth"]}')
    for index, table in enumerate(data['tables']):
        label = (f'{tag} table{index} '
                 f'headers={table["headers"]}')
        wrapper = table['wrapper']
        if not table['headers'] or table['rowCount'] <= 0:
            failures.append(
                f'{label}: table has no visible header/rows '
                f'({len(table["headers"])} headers, {table["rowCount"]} rows)')
        if (wrapper['tag'] != 'DIV' or
                '_wrap_' not in (wrapper['className'] or '')):
            failures.append(
                f'{label}: parent is not expected _wrap_ div '
                f'({wrapper["tag"]!r}, {wrapper["className"]!r})')
        if table['scrollWidth'] > table['clientWidth']:
            failures.append(
                f'{label}: table overflow scrollWidth '
                f'{table["scrollWidth"]} > clientWidth {table["clientWidth"]}')
        if wrapper['scrollWidth'] > wrapper['clientWidth']:
            failures.append(
                f'{label}: wrapper overflow scrollWidth '
                f'{wrapper["scrollWidth"]} > clientWidth '
                f'{wrapper["clientWidth"]}')
        if table['cellsOutsideContent']:
            failures.append(
                f'{label}: cells outside wrapper content box '
                f'[{wrapper["contentLeft"]}, {wrapper["contentRight"]}] '
                f'{table["cellsOutsideContent"]}')
        if width <= 520:
            if table['display'] != 'table':
                failures.append(
                    f'{label}: display {table["display"]!r}, expected "table"')
            if abs(table['width'] - wrapper['contentWidth']) > 0.5:
                failures.append(
                    f'{label}: width {table["width"]} != wrapper content '
                    f'width {wrapper["contentWidth"]}')
            if abs(table['computedWidth'] - wrapper['contentWidth']) > 0.5:
                failures.append(
                    f'{label}: computed width {table["computedWidth"]} != '
                    f'wrapper content width {wrapper["contentWidth"]}')
            if not any(row['lastCellRight'] is not None
                       for row in table['rowFill']):
                failures.append(f'{label}: no measured rows')
            for row in table['rowFill']:
                if row['lastCellRight'] is None:
                    failures.append(
                        f'{label}: row has no visible last cell '
                        f'{row["text"]!r}')
                    continue
                gap = row['lastCellRight'] - wrapper['contentRight']
                if abs(gap) > 2:
                    failures.append(
                        f'{label}: last cell right {row["lastCellRight"]} '
                        f'not within 2px of wrapper contentRight '
                        f'{wrapper["contentRight"]} (gap {gap:+.2f}px) '
                        f'row={row["text"]!r}')
            if table['lastThPaddingRight'] != '8px':
                failures.append(
                    f'{label}: last th padding-right '
                    f'{table["lastThPaddingRight"]!r} != 8px')
            if table['lastCellPaddingRight'] != '8px':
                failures.append(
                    f'{label}: last td padding-right '
                    f'{table["lastCellPaddingRight"]!r} != 8px')
        if width == 320:
            if table['firstThMinWidth'] != '0px':
                failures.append(
                    f'{label}: first th min-width '
                    f'{table["firstThMinWidth"]!r} != 0px')
            if table['firstTdMinWidth'] != '0px':
                failures.append(
                    f'{label}: first td min-width '
                    f'{table["firstTdMinWidth"]!r} != 0px')
        if table['minFontSize'] is None or table['minFontSize'] < 11:
            failures.append(
                f'{label}: table font {table["minFontSize"]}px < 11px floor')
        for th in table['thDetails']:
            if th['contrast'] < 7:
                failures.append(
                    f'{label}: th {th["text"]!r} contrast '
                    f'{th["contrast"]:.2f} < 7 '
                    f'({th["color"]} on {th["background"]})')
            if (th['borderBottomWidth'] != '2px' or
                    th['borderBottomStyle'] != 'solid' or
                    th['borderBottomColor'] != CYAN):
                failures.append(
                    f'{label}: th {th["text"]!r} border '
                    f'{th["borderBottomWidth"]} '
                    f'{th["borderBottomStyle"]} '
                    f'{th["borderBottomColor"]} != 2px solid {CYAN}')


def validate_stress(data, screen, failures):
    tag = f'320 {screen} stress'
    if data['matchedVisibleCount'] <= 0:
        failures.append(f'{tag}: no visible matched tables')
        return
    mutated = [t for t in data['tables'] if t['stressMutated']]
    if not mutated:
        failures.append(f'{tag}: no visible matched table was mutated')
    econ_tables = [t for t in mutated if t['econ']]
    if not econ_tables:
        failures.append(
            f'{tag}: ECON table was not mutated/measured on stressed table '
            f'itself; mutated headers='
            f'{[t["headers"] for t in mutated]}')
    for table in mutated:
        label = f'{tag} headers={table["headers"]}'
        if table['scrollWidth'] > table['clientWidth']:
            failures.append(
                f'{label}: stressed table overflow '
                f'{table["scrollWidth"]} > {table["clientWidth"]}')
        if table['cellsOutsideContent']:
            failures.append(
                f'{label}: stressed cells outside content box '
                f'{table["cellsOutsideContent"]}')
    for table in econ_tables:
        label = f'{tag} ECON table headers={table["headers"]}'
        cells = table['econ']
        headers = [c for c in cells if c['tag'] == 'TH']
        data_cells = [c for c in cells if c['tag'] == 'TD']
        if len(headers) != 1 or not data_cells:
            failures.append(
                f'{label}: ECON header/data cells missing '
                f'({len(headers)} header, {len(data_cells)} data cells)')
        for cell in cells:
            if not cell['contained']:
                failures.append(
                    f'{label}: ECON {cell["tag"]} {cell["text"]!r} text '
                    f'outside cell: {cell}')
            if cell['scrollWidth'] > cell['clientWidth']:
                failures.append(
                    f'{label}: ECON {cell["tag"]} {cell["text"]!r} clipped '
                    f'{cell["scrollWidth"]} > {cell["clientWidth"]}')
            if cell['textSlackToWrap'] < 8 - 0.01:
                failures.append(
                    f'{label}: ECON {cell["tag"]} {cell["text"]!r} Range '
                    f'text slack to wrapper '
                    f'{cell["textSlackToWrap"]:.2f}px < 8px')
            if cell['textSlackToCell'] < 8 - 0.01:
                failures.append(
                    f'{label}: ECON {cell["tag"]} {cell["text"]!r} Range '
                    f'text slack to cell '
                    f'{cell["textSlackToCell"]:.2f}px < 8px')
            if cell['paddingRight'] != '8px':
                failures.append(
                    f'{label}: ECON {cell["tag"]} {cell["text"]!r} '
                    f'padding-right {cell["paddingRight"]!r} != 8px')


failures = []
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True, executable_path=os.environ.get('CHROMIUM'),
        args=['--no-sandbox'])
    for width in WIDTHS:
        page = browser.new_page(viewport={'width': width, 'height': 844})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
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

            open_menu(page)
            assert click(page, 'ladder'), (width, 'Ladder nav missing')
            page.evaluate('() => window.scrollTo(0, 0)')
            maybe_shot(page,
                       f'ladder-{SHOT_PREFIX}-{width}x844.png')
            ladder = page.evaluate(MEASURE_JS)
            validate_tables(ladder, width, 'ladder', failures)

            open_menu(page)
            assert click(page, 'stats'), (width, 'Stats nav missing')
            for screen, label in (('my-players', 'my players'),
                                  ('leaders', 'league leaders')):
                assert click(page, label), (width, label)
                page.evaluate('() => window.scrollTo(0, 0)')
                maybe_shot(page,
                           f'{screen}-{SHOT_PREFIX}-{width}x844.png')
                data = page.evaluate(MEASURE_JS)
                validate_tables(data, width, screen, failures)

            if width == 320:
                for screen, label in (('my-players', 'my players'),
                                      ('leaders', 'league leaders')):
                    assert click(page, label), (width, label)
                    stats = page.evaluate(STRESS_JS)
                    page.wait_for_timeout(100)
                    data = page.evaluate(MEASURE_JS)
                    if stats['mutatedTables'] <= 0:
                        failures.append(
                            f'320 {screen} stress: no visible matched '
                            f'table mutated {stats}')
                    if stats['mutatedButtons'] <= 0:
                        failures.append(
                            f'320 {screen} stress: no visible name '
                            f'buttons mutated {stats}')
                    validate_stress(data, screen, failures)

            # Real pointer click-through: toast sits at max z-index; the
            # probe is directly under it. The click only reaches the probe
            # when #toast passes pointer events through.
            pointer = page.evaluate(
                """() => { const t = document.getElementById('toast');
                  return t ? getComputedStyle(t).pointerEvents : null; }""")
            if pointer != 'none':
                failures.append(
                    f'{width}: toast pointer-events {pointer!r} != none')
            page.evaluate(
                """() => { window.__toastProbeClicked = false;
                  GCC.toast('Tap-through probe');
                  const t = document.getElementById('toast');
                  const r = t.getBoundingClientRect();
                  const b = document.createElement('button');
                  b.id = 'toast-probe';
                  b.textContent = 'probe';
                  b.style.cssText =
                    'position:fixed;z-index:2147483646;' +
                    `left:${r.left}px;top:${r.top}px;` +
                    `width:${r.width}px;height:${r.height}px;` +
                    'opacity:0.01';
                  b.onclick = () => { window.__toastProbeClicked = true; };
                  document.body.appendChild(b); }""")
            expect(page.locator('#toast')).to_be_visible()
            box = page.locator('#toast').bounding_box()
            assert box and box['width'] > 0 and box['height'] > 0, (
                width, 'toast box')
            page.mouse.click(box['x'] + box['width'] / 2,
                             box['y'] + box['height'] / 2)
            if not page.evaluate(
                    '() => !!window.__toastProbeClicked'):
                failures.append(f'{width}: toast blocked real pointer click')
            if errors:
                failures.append(f'{width} page errors: {errors}')
        except Exception as error:
            failures.append(f'{width} flow failed: {error}')
        finally:
            page.close()
    browser.close()

if failures:
    print('visual_1053 FAIL')
    for failure in failures:
        print(' -', failure)
    raise SystemExit(1)
print(f'visual_1053 OK widths={WIDTHS}')
