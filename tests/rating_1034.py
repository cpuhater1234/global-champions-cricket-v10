"""v10.34 Playing XI rating colours: tier boundaries, surfaces, In-form.

Boundary values are set on the live save/state pool (player ``overall``
and ``form``) before opening the Playing XI, so the real adapter/sheet
tier logic renders them. No DOM attributes or test hooks are injected;
``data-rating-tier`` is only read back.
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.34.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')
HTML = GAME.read_text(encoding='utf-8')
assert '--gcc-rating-elite-on-paper: #0e6b7d' in HTML
assert 'gxi-xi-rating' in HTML and 'data-rating-tier' in HTML

# Dark-surface tokens (row OVR) and on-paper variants (bench OVR, XI Rating).
DARK = {'elite': 'rgb(62, 198, 224)', 'good': 'rgb(143, 189, 115)',
        'fair': 'rgb(201, 184, 150)', 'low': 'rgb(154, 173, 194)'}
PAPER = {'elite': 'rgb(14, 107, 125)', 'good': 'rgb(63, 107, 47)',
         'fair': 'rgb(122, 92, 46)', 'low': 'rgb(74, 93, 115)'}
NEUTRAL_TEXT = 'rgb(232, 238, 248)'
CYAN = 'rgb(62, 198, 224)'


def tier_of(v):
    return 'elite' if v >= 90 else 'good' if v >= 80 else 'fair' if v >= 65 else 'low'


def lum(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# On-paper variants clear 4.5 on cream; dark tokens clear 4.5 on indigo.
for hexv in ['0e6b7d', '3f6b2f', '7a5c2e', '4a5d73']:
    rgb = tuple(int(hexv[i:i + 2], 16) for i in (0, 2, 4))
    assert contrast(rgb, (0xF3, 0xEF, 0xE5)) >= 4.5, hexv
for hexv in ['3ec6e0', '8fbd73', 'c9b896', '9aadc2']:
    rgb = tuple(int(hexv[i:i + 2], 16) for i in (0, 2, 4))
    assert contrast(rgb, (0x0F, 0x1C, 0x2E)) >= 4.5, hexv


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

# Every tier boundary on XI rows, plus one value per tier on the bench.
XI_VALUES = [90, 89, 80, 79, 65, 64, 90, 80, 65, 64, 85]
BENCH_VALUES = [90, 80, 65, 64]

READ = """() => {
  const sh = document.getElementById('gcc-playing-xi').shadowRoot;
  const ctx = document.createElement('canvas').getContext('2d');
  const read = (e) => {
    const s = getComputedStyle(e), before = getComputedStyle(e, '::before');
    const r = e.getBoundingClientRect();
    // The dot is inline ::before content, so computed width/height are
    // 'auto' (parseFloat -> NaN). Measure the glyph at its computed font
    // for width; font-size is its height.
    ctx.font = `${before.fontStyle} ${before.fontWeight} ${before.fontSize} ${before.fontFamily}`;
    return {text: e.textContent.trim(), tier: e.dataset.ratingTier || null,
      color: s.color, display: s.display, width: r.width, height: r.height,
      borderWidth: s.borderTopWidth, borderStyle: s.borderTopStyle,
      borderColor: s.borderTopColor,
      dot: before.content, dotColor: before.color,
      dotDisplay: before.display, dotOpacity: before.opacity,
      dotVisibility: before.visibility,
      dotWidth: ctx.measureText('●').width,
      dotHeight: parseFloat(before.fontSize)};
  };
  return {
    rows: [...sh.querySelectorAll('.gxi-row .gxi-ovr')].map(read),
    bench: [...sh.querySelectorAll('.gxi-ovr-paper')].map(read),
    xi: read(sh.querySelector('.gxi-xi-rating')),
    column: [...sh.querySelectorAll('[data-form-tag="column"]')].map(read),
    narrow: [...sh.querySelectorAll('[data-form-tag="narrow"]')].map(read),
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
        json.loads(SAVE))
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("() => GCC8.ui.view === 'season'")
    # State data only: set overall/form on the pool players in the XI and
    # on the bench, then let the normal editXI flow render the sheet.
    page.evaluate("""([xiValues, benchValues]) => {
      const s = GCC.state;
      const by = new Map(s.pool.map((pl) => [pl.id, pl]));
      s.xi.forEach((id, i) => { by.get(id).overall = xiValues[i]; by.get(id).form = 3; });
      const bench = s.teams[s.userClub.abbr].filter((id) => !s.xi.includes(id));
      benchValues.forEach((v, i) => { by.get(bench[i]).overall = v; });
    }""", [XI_VALUES, BENCH_VALUES])
    page.evaluate("() => GCC8.dispatch('editXI')")
    page.wait_for_function(
        "() => document.getElementById('gcc-playing-xi')?.shadowRoot?.querySelector('.gxi-ovr')")

    out = page.evaluate(READ)

    # Row OVR: every boundary value rendered, tier + dark-token colour.
    row_values = sorted(int(r['text']) for r in out['rows'])
    assert row_values == sorted(XI_VALUES), out['rows']
    for boundary in (90, 89, 80, 79, 65, 64):
        assert boundary in row_values, (boundary, row_values)
    for r in out['rows']:
        v = int(r['text'])
        assert r['tier'] == tier_of(v), r
        assert r['color'] == DARK[tier_of(v)], r
    assert {r['tier'] for r in out['rows']} == {'elite', 'good', 'fair', 'low'}

    # Bench OVR: one per tier, tier + on-paper colour.
    bench_values = sorted(int(r['text']) for r in out['bench'])
    assert bench_values == sorted(BENCH_VALUES), out['bench']
    for r in out['bench']:
        v = int(r['text'])
        assert r['tier'] == tier_of(v), r
        assert r['color'] == PAPER[tier_of(v)], r
    assert {r['tier'] for r in out['bench']} == {'elite', 'good', 'fair', 'low'}

    # XI Rating: tier matches its value, on-paper colour for that tier.
    xi_value = int(out['xi']['text'])
    assert out['xi']['tier'] == tier_of(xi_value), out['xi']
    assert out['xi']['color'] == PAPER[tier_of(xi_value)], out['xi']

    # XI Rating in every tier: set the whole XI to one value per tier and
    # re-render through the normal editXI flow. editXI is only bound from
    # season/finals, so return to the season view before each dispatch.
    def return_to_season():
        page.locator('button[data-focus-key="confirm-xi"]').click()
        page.wait_for_function("() => GCC8.ui.view === 'season'")

    # XI Rating is the engine profile's weighted overall, not a plain
    # average of player overall, so drive every rating field on the XI
    # players and expect the tier the profile lands in.
    for value, expected in ((95, 'elite'), (85, 'good'), (55, 'fair'), (30, 'low')):
        return_to_season()
        page.evaluate("""(v) => {
          const s = GCC.state;
          const by = new Map(s.pool.map((pl) => [pl.id, pl]));
          s.xi.forEach((id) => {
            const pl = by.get(id);
            for (const k of Object.keys(pl)) {
              if (typeof pl[k] === 'number'
                  && /ovr|overall|bat|bowl|field|keep|rating|score|pace|spin/i.test(k)) {
                pl[k] = v;
              }
            }
          });
          GCC8.dispatch('editXI');
        }""", value)
        page.wait_for_function(
            """(t) => document.getElementById('gcc-playing-xi')?.shadowRoot
              ?.querySelector('.gxi-xi-rating')?.dataset.ratingTier === t""",
            arg=expected)
        xi = page.evaluate(READ)['xi']
        assert tier_of(int(xi['text'])) == expected, xi
        assert xi['tier'] == expected, xi
        assert xi['color'] == PAPER[expected], xi
    # Restore boundary values/form for the In-form checks below.
    return_to_season()
    page.evaluate("""(xiValues) => {
      const s = GCC.state;
      const by = new Map(s.pool.map((pl) => [pl.id, pl]));
      s.xi.forEach((id, i) => { by.get(id).overall = xiValues[i]; by.get(id).form = 3; });
      GCC8.dispatch('editXI');
    }""", XI_VALUES)
    page.wait_for_function(
        "() => document.getElementById('gcc-playing-xi')?.shadowRoot?.querySelector('.gxi-ovr')")
    out = page.evaluate(READ)

    # Desktop "In form" (Form column at 1280px): required, visible,
    # neutral text with a cyan dot, and no pill border.
    column = [f for f in out['column'] if f['text'] == 'In form']
    assert len(column) == len(XI_VALUES), out['column']
    for f in column:
        assert f['display'] != 'none' and f['width'] > 0 and f['height'] > 0, f
        assert f['color'] == NEUTRAL_TEXT, f
        assert '●' in f['dot'] and f['dotColor'] == CYAN, f
        assert f['dotDisplay'] != 'none' and f['dotVisibility'] != 'hidden', f
        assert float(f['dotOpacity']) > 0, f
        assert f['dotWidth'] > 0 and f['dotHeight'] > 0, f
        assert f['borderWidth'] == '0px', f

    # Narrow "In form" pill at 390px: required, visible, neutral text,
    # cyan dot, and the cyan border (asserted on the narrow pill only).
    page.set_viewport_size({'width': 390, 'height': 844})
    page.wait_for_function("""() => {
      const e = document.getElementById('gcc-playing-xi').shadowRoot
        .querySelector('[data-form-tag="narrow"]');
      return e && e.getBoundingClientRect().width > 0;
    }""")
    narrow_out = page.evaluate(READ)
    narrow = [f for f in narrow_out['narrow'] if f['text'] == 'In form']
    assert len(narrow) == len(XI_VALUES), narrow_out['narrow']
    for f in narrow:
        assert f['display'] != 'none' and f['width'] > 0 and f['height'] > 0, f
        assert f['color'] == NEUTRAL_TEXT, f
        assert '●' in f['dot'] and f['dotColor'] == CYAN, f
        assert f['dotDisplay'] != 'none' and f['dotVisibility'] != 'hidden', f
        assert float(f['dotOpacity']) > 0, f
        assert f['dotWidth'] > 0 and f['dotHeight'] > 0, f
        assert f['borderWidth'] == '1px' and f['borderStyle'] == 'solid', f
        assert f['borderColor'] == CYAN, f

    assert not errors, errors
    print('rating_1034 OK', {'rows': row_values, 'bench': bench_values,
                             'xi': out['xi'], 'column': len(column),
                             'narrow': len(narrow)})
