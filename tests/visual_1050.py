"""v10.50 ladder/stats table and Draft Pool geometry regressions.

Covers the width matrix (320, 360, 390, 393, 412, 430, 1280):
- Ladder/stats tables at scrollLeft 0: table.scrollWidth <= table.clientWidth;
  every visible cell sits within the table's own bounds and every row is
  horizontally within the viewport. Each table's parentElement is the expected
  _wrap_ element.
- At all widths: every visible cell sits inside the wrapper's content box
  (1px rounding tolerance) and wrapper.scrollWidth <= wrapper.clientWidth.
- At the six phone widths (320..430): the table fills its card. The wrapper's
  contentLeft/contentRight are computed from
  rect.left + wrapper.clientLeft + paddingLeft and
  rect.left + wrapper.clientLeft + wrapper.clientWidth - paddingRight; every
  visible row's last visible cell right edge must satisfy
  abs(lastCell.right - contentRight) <= 2. Table computed display must be
  'table' and table width must equal the wrapper content width. At each phone
  width at least one ladder table and one stats table with a measured row
  must be present, so the fill check cannot pass vacuously.
- PTS/NRR/ECON cells fit (scrollWidth <= clientWidth). NRR is hidden by the
  existing hideNarrow rule below 641px, so visible widths are collected and
  reported; the check must actually exercise NRR at a width where it shows.
- At 320px the first th/td computed min-width is 0px. The 104px rule being
  overridden comes from src/styles/shell1042.css:
  @media (max-width:520px) { table td:first-child, table th:first-child {
  min-width:104px } }.
- Draft Pool names satisfy both scrollWidth <= clientWidth and no active
  ellipsis; wrapping only breaks at spaces/hyphens at 320px (any mid-word
  breaks are reported), and the last row is fully inside the pool's scroll
  container after scrolling to the bottom.
- document.documentElement.scrollWidth <= innerWidth at every width.
- Playing XI shadow-root label font-size baseline is 10px and stays 10px.
- Optional SAVE_SHOTS=1 writes screenshots to docs/visual-10.50/ using
  SHOT_PREFIX (default: after), e.g. ladder-before-320x844.png.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
_gcc_file = os.environ.get('GCC_FILE')
GAME = Path(_gcc_file) if _gcc_file else ROOT / 'releases' / 'playable' / 'GCC-Unified-10.50.html'
if not GAME.is_absolute():
    GAME = ROOT / GAME
SAVE = json.loads((ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(encoding='utf-8'))
SHOTS_DIR = ROOT / 'docs' / 'visual-10.50'
SAVE_SHOTS = os.environ.get('SAVE_SHOTS') == '1'
SHOT_PREFIX = os.environ.get('SHOT_PREFIX', 'after')
WIDTHS = (320, 360, 390, 393, 412, 430, 1280)

# Recorded current computed font-size of Playing XI shadow-root labels
# (.gxi-th) in v10.49 at 320px and 1280px. The shell 11px floor must not
# reach the Playing XI shadow root.
PLAYING_XI_LABEL_FONT_SIZE = 10.0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(GAME.read_bytes())

    def log_message(self, *args):
        pass


def click(page, label, starts=False):
    ok = page.evaluate(
        """({text, starts}) => {
          const button = [...document.querySelectorAll('button')].find(item => {
            if (!item.checkVisibility()) return false;
            const label = item.innerText.trim().toLowerCase();
            return starts ? label.startsWith(text) : label === text;
          });
          if (!button) return false;
          button.click();
          return true;
        }""",
        {'text': label.lower(), 'starts': starts},
    )
    page.wait_for_timeout(450)
    return ok


def wait_for_ready_button(page, prefix, timeout=15000):
    page.wait_for_function(
        """n => {
          const ready = window.GCC8?.read?.storageReady;
          if (typeof ready !== 'function' || !ready()) return false;
          return [...document.querySelectorAll('button')].some(b =>
            b.checkVisibility() &&
            b.innerText.trim().toLowerCase().startsWith(n) &&
            !b.disabled);
        }""",
        arg=prefix.lower(),
        timeout=timeout,
    )


def open_menu(page):
    page.evaluate(
        """() => {
          const menu = document.querySelector('[class*=_hudMenuToggle_]');
          const navVisible = [...document.querySelectorAll('button')].some(
            button => button.checkVisibility() &&
              ['FIXTURES', 'LADDER', 'STATS'].includes(button.innerText.trim()));
          if (menu && !navVisible) menu.click();
        }"""
    )
    page.wait_for_timeout(250)


def maybe_shot(page, name):
    if not SAVE_SHOTS:
        return
    if (page.viewport_size or {}).get('width', 0) > 430:
        return
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS_DIR / name), full_page=False)


MID_WORD_JS = r"""
function midWordBreaks(el) {
  // A line break between two characters that are neither whitespace nor a
  // hyphen means a name broke mid-word.
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const txt = node.textContent;
    if (!txt.trim()) continue;
    const range = document.createRange();
    const lines = [];
    let currentTop = null;
    let current = [];
    for (let i = 0; i < txt.length; i++) {
      range.setStart(node, i);
      range.setEnd(node, i + 1);
      const r = range.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        // Empty/whitespace range; keep it with the current line.
        if (currentTop !== null) current.push(i);
        continue;
      }
      const top = Math.round(r.top * 2) / 2;
      if (currentTop === null || Math.abs(top - currentTop) <= 1) {
        currentTop = top;
        current.push(i);
      } else {
        lines.push(current);
        currentTop = top;
        current = [i];
      }
    }
    if (current.length) lines.push(current);
    for (let li = 0; li < lines.length - 1; li++) {
      const lastIdx = lines[li][lines[li].length - 1];
      const nextIdx = lines[li + 1][0];
      const a = txt[lastIdx];
      const b = txt[nextIdx];
      if (!/\s|-/.test(a) && !/\s|-/.test(b)) {
        return {text: txt.trim(), before: a, after: b};
      }
    }
  }
  return null;
}
"""

TABLE_MEASURE_JS = (
    "() => {"
    + MID_WORD_JS
    + r"""
  const tables = [];
  for (const table of document.querySelectorAll('table')) {
    if (!table.checkVisibility()) continue;
    table.scrollLeft = 0;
    const rect = table.getBoundingClientRect();
    const wrapper = table.parentElement;
    const wRect = wrapper.getBoundingClientRect();
    const wCs = getComputedStyle(wrapper);
    const contentLeft = wRect.left + wrapper.clientLeft +
      parseFloat(wCs.paddingLeft);
    const contentRight = wRect.left + wrapper.clientLeft +
      wrapper.clientWidth - parseFloat(wCs.paddingRight);
    const contentWidth = contentRight - contentLeft;
    const allThs = [...table.querySelectorAll('thead th')];
    const visibleThs = allThs.filter(th =>
      th.checkVisibility() && getComputedStyle(th).display !== 'none');
    const headers = visibleThs.map(th => th.innerText.trim().toUpperCase());
    const visibleCell = el => el && el.checkVisibility() &&
      getComputedStyle(el).display !== 'none';
    const cells = [...table.querySelectorAll('th,td')].filter(visibleCell);
    const cellsOutsideContent = cells
      .filter(cell => {
        const r = cell.getBoundingClientRect();
        return r.left < contentLeft - 1 || r.right > contentRight + 1;
      })
      .map(cell => {
        const r = cell.getBoundingClientRect();
        return {
          text: cell.innerText.trim().slice(0, 30),
          left: r.left,
          right: r.right,
          contentLeft,
          contentRight,
        };
      })
      .slice(0, 8);
    const cellsOutside = cells
      .filter(cell => {
        const r = cell.getBoundingClientRect();
        return r.left < rect.left - 0.5 || r.right > rect.right + 0.5;
      })
      .map(cell => {
        const r = cell.getBoundingClientRect();
        return {
          text: cell.innerText.trim().slice(0, 30),
          left: r.left,
          right: r.right,
        };
      })
      .slice(0, 8);
    const rows = [...table.querySelectorAll('tbody tr')].filter(visibleCell);
    const rowFill = rows.map(row => {
      const visible = [...row.children].filter(visibleCell);
      const lastCell = visible[visible.length - 1];
      const lr = lastCell ? lastCell.getBoundingClientRect() : null;
      return {
        text: row.innerText.trim().slice(0, 40),
        lastCellText: lastCell ? lastCell.innerText.trim().slice(0, 20) : null,
        lastCellRight: lr ? lr.right : null,
      };
    });
    const rowsOutsideViewport = rows
      .map(row => ({row, r: row.getBoundingClientRect()}))
      .filter(item => item.r.left < -0.5 ||
        item.r.right > window.innerWidth + 0.5)
      .map(item => ({
        text: item.row.innerText.trim().slice(0, 30),
        left: item.r.left,
        right: item.r.right,
        viewport: window.innerWidth,
      }))
      .slice(0, 5);
    const targetCells = [];
    const targetHeaders = [];
    for (const th of visibleThs) {
      const label = th.innerText.trim().toUpperCase();
      if (!['PTS', 'NRR', 'ECON'].includes(label)) continue;
      targetHeaders.push(label);
      const column = th.cellIndex;
      const headerCell = {
        header: label,
        tag: 'TH',
        text: label,
        scrollWidth: th.scrollWidth,
        clientWidth: th.clientWidth,
      };
      targetCells.push(headerCell);
      for (const row of table.querySelectorAll('tr')) {
        const cell = row.children[column];
        if (!visibleCell(cell)) continue;
        targetCells.push({
          header: label,
          tag: cell.tagName,
          text: cell.innerText.trim(),
          scrollWidth: cell.scrollWidth,
          clientWidth: cell.clientWidth,
        });
      }
    }
    const nameColumn = headers.findIndex(
      header => header === 'PLAYER' || header === 'CLUB');
    const midWordNameBreaks = [];
    if (nameColumn >= 0) {
      const columnIndex = visibleThs[nameColumn]?.cellIndex;
      if (columnIndex != null) {
        for (const row of rows) {
          const cell = row.children[columnIndex];
          if (!visibleCell(cell)) continue;
          const broken = midWordBreaks(cell);
          if (broken) midWordNameBreaks.push(broken);
        }
      }
    }
    const firstTh = table.querySelector('thead th');
    const firstTd = table.querySelector('tbody td');
    tables.push({
      headers,
      display: getComputedStyle(table).display,
      width: rect.width,
      scrollLeft: table.scrollLeft,
      scrollWidth: table.scrollWidth,
      clientWidth: table.clientWidth,
      rect: {left: rect.left, right: rect.right},
      wrapper: {
        tag: wrapper.tagName,
        className: wrapper.className,
        clientLeft: wrapper.clientLeft,
        clientWidth: wrapper.clientWidth,
        scrollWidth: wrapper.scrollWidth,
        contentLeft,
        contentRight,
        contentWidth,
        paddingLeft: wCs.paddingLeft,
        paddingRight: wCs.paddingRight,
        rect: {left: wRect.left, right: wRect.right},
      },
      rowFill,
      cellsOutsideContent,
      cellsOutside,
      rowsOutsideViewport,
      targetHeaders,
      targetCells,
      firstThMinWidth: firstTh ? getComputedStyle(firstTh).minWidth : null,
      firstTdMinWidth: firstTd ? getComputedStyle(firstTd).minWidth : null,
      midWordNameBreaks,
    });
  }
  return {
    rootScrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    tables,
  };
}"""
)

DRAFT_NAMES_JS = (
    "() => {"
    + MID_WORD_JS
    + r"""
  const pool = document.querySelector('[class*=_scrollPool_]');
  if (!pool) return {error: 'draft pool scroll container missing'};
  pool.scrollTop = 0;
  const poolRect = pool.getBoundingClientRect();
  const names = [...pool.querySelectorAll('span[class*="_name_"]')]
    .filter(name => name.checkVisibility());
  const measured = names.map(name => {
    const cs = getComputedStyle(name);
    const rect = name.getBoundingClientRect();
    const overflowClipped = ['hidden', 'clip'].includes(cs.overflowX) ||
      ['hidden', 'clip'].includes(cs.overflowY);
    return {
      text: name.textContent.trim(),
      scrollWidth: name.scrollWidth,
      clientWidth: name.clientWidth,
      textOverflow: cs.textOverflow,
      whiteSpace: cs.whiteSpace,
      overflowX: cs.overflowX,
      overflowY: cs.overflowY,
      activeEllipsis: cs.textOverflow === 'ellipsis' && overflowClipped &&
        name.scrollWidth > name.clientWidth,
      left: rect.left,
      right: rect.right,
      poolLeft: poolRect.left,
      poolRight: poolRect.right,
      midWordBreak: midWordBreaks(name),
    };
  });
  return {
    rootScrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    nameCount: measured.length,
    names: measured,
    poolRect: {
      left: poolRect.left,
      right: poolRect.right,
      top: poolRect.top,
      bottom: poolRect.bottom,
      scrollWidth: pool.scrollWidth,
      clientWidth: pool.clientWidth,
    },
  };
}"""
)

DRAFT_BOTTOM_JS = r"""
() => {
  const pool = document.querySelector('[class*=_scrollPool_]');
  if (!pool) return {error: 'draft pool scroll container missing'};
  const rows = [...pool.querySelectorAll('article')]
    .filter(row => row.checkVisibility());
  const last = rows[rows.length - 1];
  const pr = pool.getBoundingClientRect();
  const lr = last ? last.getBoundingClientRect() : null;
  const inner = {
    left: pr.left + pool.clientLeft,
    right: pr.left + pool.clientLeft + pool.clientWidth,
    top: pr.top + pool.clientTop,
    bottom: pr.top + pool.clientTop + pool.clientHeight,
  };
  return {
    scrollTop: pool.scrollTop,
    scrollHeight: pool.scrollHeight,
    clientHeight: pool.clientHeight,
    pool: inner,
    last: lr ? {left: lr.left, right: lr.right, top: lr.top, bottom: lr.bottom} : null,
    lastText: last ? last.innerText.trim() : null,
    rowCount: rows.length,
  };
}
"""


def validate_tables(data, width, screen, failures, nrr_widths):
    if data['rootScrollWidth'] > data['innerWidth']:
        failures.append(
            f'{width} {screen}: page horizontal overflow '
            f'{data["rootScrollWidth"]} > {data["innerWidth"]}')
    if not data['tables']:
        failures.append(f'{width} {screen}: no visible tables found')
        return
    # Expected target columns must actually be present and visible, with
    # data cells -- otherwise the clipping checks below are vacuous.
    # NRR is hidden on narrow ladder by design; require it at 1280 only.
    expected = []
    if screen == 'ladder':
        expected.append('PTS')
        if width == 1280:
            expected.append('NRR')
    if screen.startswith('stats'):
        expected.append('ECON')
    for header in expected:
        heads = [t for table in data['tables']
                 for t in table['targetCells']
                 if t['header'] == header and t['tag'] == 'TH']
        cells = [t for table in data['tables']
                 for t in table['targetCells']
                 if t['header'] == header and t['tag'] == 'TD']
        if not heads:
            failures.append(
                f'{width} {screen}: expected visible {header} header, '
                f'found none; headers='
                f'{[table["headers"] for table in data["tables"]]}')
        if not cells:
            failures.append(
                f'{width} {screen}: expected visible {header} data '
                f'cells, found none')
    for index, table in enumerate(data['tables']):
        label = f'{width} {screen} table{index} headers={table["headers"]}'
        wrapper = table['wrapper']
        if (wrapper['tag'] != 'DIV'
                or '_wrap_' not in (wrapper['className'] or '')):
            failures.append(
                f'{label}: table.parentElement is not the expected _wrap_ '
                f'element (tag={wrapper["tag"]!r}, '
                f'class={wrapper["className"]!r})')
        if table['scrollLeft'] != 0:
            failures.append(f'{label}: scrollLeft={table["scrollLeft"]}, expected 0')
        if table['scrollWidth'] > table['clientWidth']:
            failures.append(
                f'{label}: overflow scrollWidth {table["scrollWidth"]} > '
                f'clientWidth {table["clientWidth"]}')
        if wrapper['scrollWidth'] > wrapper['clientWidth']:
            failures.append(
                f'{label}: wrapper overflow scrollWidth '
                f'{wrapper["scrollWidth"]} > clientWidth '
                f'{wrapper["clientWidth"]}')
        if table['cellsOutsideContent']:
            failures.append(
                f'{label}: visible cells outside wrapper content box '
                f'[{wrapper["contentLeft"]}, {wrapper["contentRight"]}] '
                f'{table["cellsOutsideContent"]}')
        if table['cellsOutside']:
            failures.append(
                f'{label}: visible cells outside table bounds '
                f'{table["cellsOutside"]}')
        if table['rowsOutsideViewport']:
            failures.append(
                f'{label}: row bbox outside viewport '
                f'{table["rowsOutsideViewport"]}')
        if width <= 430:
            if not any(row['lastCellRight'] is not None
                       for row in table['rowFill']):
                failures.append(
                    f'{label}: no measured rows; fill check would be vacuous')
            if table['display'] != 'table':
                failures.append(
                    f'{label}: computed display {table["display"]!r}, '
                    f'expected "table"')
            if abs(table['width'] - wrapper['contentWidth']) > 0.5:
                failures.append(
                    f'{label}: table width {table["width"]} != wrapper '
                    f'content width {wrapper["contentWidth"]}')
            for row in table['rowFill']:
                if row['lastCellRight'] is None:
                    continue
                gap = row['lastCellRight'] - wrapper['contentRight']
                if abs(gap) > 2:
                    failures.append(
                        f'{label}: row last cell right {row["lastCellRight"]} '
                        f'!= wrapper contentRight {wrapper["contentRight"]} '
                        f'(gap {gap:+.2f}px) row={row["text"]!r}')
        if width == 320:
            if table['firstThMinWidth'] != '0px':
                failures.append(
                    f'{label}: first th min-width {table["firstThMinWidth"]} '
                    f'(expected 0px; 104px rule from src/styles/shell1042.css)')
            if table['firstTdMinWidth'] != '0px':
                failures.append(
                    f'{label}: first td min-width {table["firstTdMinWidth"]} '
                    f'(expected 0px; 104px rule from src/styles/shell1042.css)')
        if screen == 'ladder' and 'NRR' in table['headers']:
            nrr_widths.add(width)
        for target in table['targetCells']:
            if target['scrollWidth'] > target['clientWidth']:
                failures.append(
                    f'{label}: {target["header"]} {target["tag"]} '
                    f'"{target["text"]}" clipped '
                    f'scrollWidth {target["scrollWidth"]} > '
                    f'clientWidth {target["clientWidth"]}')
        if table['midWordNameBreaks']:
            failures.append(
                f'{label}: mid-word name breaks at {width}px '
                f'{table["midWordNameBreaks"][:3]}')


def validate_draft_names(data, width, failures):
    if data.get('error'):
        failures.append(f'{width} draft: {data["error"]}')
        return
    if data['rootScrollWidth'] > data['innerWidth']:
        failures.append(
            f'{width} draft: page horizontal overflow '
            f'{data["rootScrollWidth"]} > {data["innerWidth"]}')
    if not data['nameCount']:
        failures.append(f'{width} draft: no visible Draft Pool names found')
        return
    names = data['names']
    narrow = width <= 520
    clipped = [
        name for name in names
        if name['scrollWidth'] > name['clientWidth']
    ]
    if clipped:
        failures.append(
            f'{width} draft: {len(clipped)}/{len(names)} names clipped '
            f'scrollWidth > clientWidth; examples {clipped[:3]}')
    active = [name for name in names if name['activeEllipsis']]
    if active:
        failures.append(
            f'{width} draft: active ellipsis on {len(active)}/{len(names)} '
            f'names; examples {active[:3]}')
    if narrow:
        ellipsis_mode = [name for name in names
                         if name['textOverflow'] == 'ellipsis']
        if ellipsis_mode:
            failures.append(
                f'{width} draft: ellipsis mode still computed on '
                f'{len(ellipsis_mode)}/{len(names)} names; examples '
                f'{ellipsis_mode[:2]}')
    else:
        # 1280 must be unchanged: v10.50 CSS is confined to <=520px.
        changed = [name for name in names
                   if name['textOverflow'] != 'ellipsis']
        if changed:
            failures.append(
                f'{width} draft: 1280 desktop name style changed; '
                f'{len(changed)}/{len(names)} not ellipsis baseline '
                f'{changed[:2]}')
    outside = [
        name for name in names
        if name['left'] < name['poolLeft'] - 0.5 or
        name['right'] > name['poolRight'] + 0.5
    ]
    if outside:
        failures.append(f'{width} draft: names outside pool {outside[:3]}')
    mid_word = [name['midWordBreak'] for name in names
                if name['midWordBreak']]
    if width == 320:
        print(
            'REPORT mid-word Draft Pool name breaks at 320px: '
            + (json.dumps(mid_word[:5]) if mid_word else 'none'))
    if mid_word:
        failures.append(f'{width} draft: mid-word name breaks {mid_word[:3]}')


def check_playing_xi(page, width, failures):
    page.evaluate("() => GCC8.dispatch('editXI')")
    page.wait_for_function(
        """() => {
          const host = document.getElementById('gcc-playing-xi');
          return Boolean(host && host.shadowRoot &&
            host.shadowRoot.querySelector('.gxi-th'));
        }"""
    )
    labels = page.evaluate(
        """() => {
          const sr = document.getElementById('gcc-playing-xi').shadowRoot;
          return [...sr.querySelectorAll('.gxi-th')]
            .filter(el => el.checkVisibility())
            .map(el => ({
              text: el.textContent.trim(),
              fontSize: parseFloat(getComputedStyle(el).fontSize),
            }));
        }"""
    )
    if not labels:
        failures.append(f'{width} Playing XI: no visible .gxi-th labels')
        return
    wrong = [label for label in labels
             if label['fontSize'] != PLAYING_XI_LABEL_FONT_SIZE]
    if wrong:
        failures.append(
            f'{width} Playing XI: label font-size changed from '
            f'{PLAYING_XI_LABEL_FONT_SIZE}px: {wrong[:5]}')


server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
failures = []
nrr_widths = set()
nrr_cells_checked = 0

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=os.environ.get('CHROMIUM'),
            args=['--no-sandbox'],
        )
        for width in WIDTHS:
            # --- Saved career: ladder, stats, Playing XI ---
            page = browser.new_page(viewport={'width': width, 'height': 844})
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            try:
                page.goto(f'http://127.0.0.1:{server.server_port}/',
                          wait_until='domcontentloaded')
                page.evaluate(
                    """values => {
                      localStorage.clear();
                      for (const [key, value] of Object.entries(values)) {
                        if (key !== 'gcc-active-tab') localStorage.setItem(key, value);
                      }
                    }""",
                    SAVE,
                )
                page.reload(wait_until='domcontentloaded')
                expect(page.get_by_role(
                    'button', name='Continue career', exact=True)).to_be_visible()
                page.get_by_role(
                    'button', name='Continue career', exact=True).click()
                page.wait_for_function("() => GCC8.ui.view === 'season'")

                page.evaluate('() => window.scrollTo(0, 0)')
                open_menu(page)
                assert click(page, 'ladder'), (width, 'Ladder navigation missing')
                maybe_shot(page, f'ladder-{SHOT_PREFIX}-{width}x844.png')
                ladder = page.evaluate(TABLE_MEASURE_JS)
                validate_tables(ladder, width, 'ladder', failures, nrr_widths)

                open_menu(page)
                assert click(page, 'stats'), (width, 'Stats navigation missing')
                assert click(page, 'my players'), (width, 'My Players missing')
                page.evaluate('() => window.scrollTo(0, 0)')
                maybe_shot(page, f'stats-{SHOT_PREFIX}-{width}x844.png')
                my_players = page.evaluate(TABLE_MEASURE_JS)
                validate_tables(my_players, width, 'stats-my-players',
                                failures, nrr_widths)

                assert click(page, 'league leaders'), (width, 'League Leaders missing')
                leaders = page.evaluate(TABLE_MEASURE_JS)
                validate_tables(leaders, width, 'stats-league-leaders',
                                failures, nrr_widths)

                if width <= 430:
                    ladder_measured = sum(
                        1 for table in ladder['tables']
                        if any(row['lastCellRight'] is not None
                               for row in table['rowFill']))
                    stats_measured = sum(
                        1 for table in (my_players['tables'] + leaders['tables'])
                        if any(row['lastCellRight'] is not None
                               for row in table['rowFill']))
                    if ladder_measured < 1:
                        failures.append(
                            f'{width} ladder: expected at least one ladder '
                            f'table with a measured row; visible tables='
                            f'{len(ladder["tables"])}')
                    if stats_measured < 1:
                        failures.append(
                            f'{width} stats: expected at least one stats '
                            f'table with a measured row; visible tables='
                            f'{len(my_players["tables"] + leaders["tables"])}')

                for table in (ladder, my_players, leaders):
                    nrr_cells_checked += sum(
                        1 for item in table['tables']
                        for cell in item['targetCells']
                        if cell['header'] == 'NRR')

                check_playing_xi(page, width, failures)
                if errors:
                    failures.append(f'{width} season page errors: {errors}')
            except Exception as error:
                failures.append(f'{width} season flow failed: {error}')
            finally:
                page.close()

            # --- Fresh career: Draft Pool ---
            page = browser.new_page(viewport={'width': width, 'height': 844})
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            try:
                page.goto(f'http://127.0.0.1:{server.server_port}/',
                          wait_until='domcontentloaded')
                wait_for_ready_button(page, 'new career')
                for label in (
                    'new career', 'meet the franchises', 'reveal all',
                    'choose your club', 'inspect & select', 'take charge',
                    'skip to end', 'proceed to draft order', 'reveal all',
                    'enter the draft room',
                ):
                    if not click(page, label, starts=True):
                        raise AssertionError(f'{width} draft: missing "{label}"')
                # CPU picks auto-run on a timer before the user's pick; skip
                # straight to it so the Draft Pool renders its active-pick
                # layout (Draft buttons present, narrowest name column) at
                # every width instead of depending on animation timing.
                page.wait_for_timeout(300)
                if not click(page, 'skip to my pick', starts=True):
                    raise AssertionError(f'{width} draft: missing "skip to my pick"')
                page.wait_for_function(
                    """() => [...document.querySelectorAll('button')].some(
                      b => b.checkVisibility() && b.innerText.trim() === 'Draft')"""
                )
                page.wait_for_timeout(200)
                draft_buttons = page.evaluate(
                    """() => [...document.querySelectorAll('button')].filter(
                      b => b.checkVisibility() && b.innerText.trim() === 'Draft').length"""
                )
                if draft_buttons == 0:
                    failures.append(f'{width} draft: no visible Draft buttons')
                page.evaluate(
                    """() => {
                      const pool = document.querySelector('[class*=_scrollPool_]');
                      if (pool) {
                        pool.scrollTop = 0;
                        pool.scrollIntoView({block: 'start'});
                      }
                    }"""
                )
                page.wait_for_timeout(150)
                maybe_shot(page, f'draft-pool-{SHOT_PREFIX}-{width}x844.png')
                names = page.evaluate(DRAFT_NAMES_JS)
                validate_draft_names(names, width, failures)

                page.evaluate(
                    """() => {
                      const pool = document.querySelector('[class*=_scrollPool_]');
                      if (pool) pool.scrollTop = pool.scrollHeight;
                    }"""
                )
                page.wait_for_timeout(120)
                bottom = page.evaluate(DRAFT_BOTTOM_JS)
                if bottom.get('error'):
                    failures.append(f'{width} draft bottom: {bottom["error"]}')
                elif not bottom['last']:
                    failures.append(f'{width} draft: last row not found')
                else:
                    pool_box = bottom['pool']
                    last = bottom['last']
                    inside = (
                        last['left'] >= pool_box['left'] - 0.5 and
                        last['right'] <= pool_box['right'] + 0.5 and
                        last['top'] >= pool_box['top'] - 0.5 and
                        last['bottom'] <= pool_box['bottom'] + 0.5
                    )
                    if not inside:
                        failures.append(
                            f'{width} draft: last row not fully inside scroll '
                            f'container after scrolling bottom: last={last} '
                            f'pool={pool_box} text={bottom["lastText"]!r}')
                if errors:
                    failures.append(f'{width} draft page errors: {errors}')
            except Exception as error:
                failures.append(f'{width} draft flow failed: {error}')
            finally:
                page.close()
        browser.close()
finally:
    server.shutdown()

print('REPORT ladder NRR visible at widths: '
      + (str(sorted(nrr_widths)) if nrr_widths else '[]'))
print(f'REPORT NRR cells checked: {nrr_cells_checked}')
if not nrr_widths:
    failures.append('NRR was never visible on the ladder; nothing tested')
if nrr_cells_checked == 0:
    failures.append('No visible NRR cells were checked')

if failures:
    print('FAIL v10.50 geometry checks:')
    for failure in failures:
        print(' -', failure)
    raise SystemExit(1)
print('visual_1050 OK')
