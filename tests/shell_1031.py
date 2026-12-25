from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, subprocess, sys, tempfile, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.31.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')
HTML = GAME.read_text(encoding='utf-8')

# 10.31 must not keep the green fallbacks or invent a raw hex replacement.
assert '1b6b45' not in HTML.lower()
assert "colour:presentationClub.c||'#193d31'" not in HTML
assert 'colour:r="var(--gcc-line-600)",size:' in HTML
assert '--club:var(--gcc-line-600)' in HTML
# Deliberate raw-hex exception: black crest ink and its overlay branch key.
assert 'return .2126*r+.7152*n+.0722*i>.179?"#000000":"#ffffff"' in HTML
assert 'd=i==="#000000"' in HTML
# Contrast-safe stripe fallback precedes (and is overridden by) relative OKLCH.
FALLBACK_CSS = 'border-top-color:color-mix(in srgb, var(--club) 50%, var(--gcc-paper))'
assert FALLBACK_CSS in HTML
assert HTML.index(FALLBACK_CSS) < HTML.index('@supports (color: oklch(from red l c h))')


def run_build_with_base(content):
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / 'releases/playable/GCC-Unified-10.30.html'
        base.parent.mkdir(parents=True)
        base.write_text(content, encoding='utf-8')
        return subprocess.run(
            [sys.executable, str(ROOT / 'scripts/build1031.py')],
            cwd=td, capture_output=True, text=True,
        )


for broken_base in ('no match sheet heading\n', "SELECTORS' DESK SELECTORS' DESK\n"):
    result = run_build_with_base(broken_base)
    assert result.returncode != 0 and 'AssertionError' in result.stderr, result


def rgb(hex_colour):
    h = hex_colour.lstrip('#').lower()
    return f'rgb({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)})'


def luminance(colour):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(value) for value in colour[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


HEADER_BG = (0x16, 0x23, 0x38)  # --gcc-surface-raised
PAPER_BG = (0xF3, 0xEF, 0xE5)   # --gcc-paper


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(GAME.read_bytes())


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'


def seed(page, save=None):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
        save if save is not None else json.loads(SAVE),
    )
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")


def save_with_club_colour(value):
    data = json.loads(SAVE)
    state = json.loads(data['gcc-save-v10'])
    if value is None:
        state['state']['userClub'].pop('c', None)
    else:
        state['state']['userClub']['c'] = value
    data['gcc-save-v10'] = json.dumps(state)
    return data


def enter(page):
    page.evaluate("()=>GCC8.dispatch('editXI')")
    page.wait_for_selector('#gcc-playing-xi')
    page.wait_for_timeout(400)


FOCUS = """()=>{
  const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
  const a = sh?.activeElement || null;
  const d = document.activeElement || null;
  return {
    docTag: d?.tagName || null,
    docId: d?.id || null,
    shadowKey: a?.dataset?.focusKey || null,
    shadowTag: a?.tagName || null,
  };
}"""


HEAD = """()=>{const h=document.querySelector('header');return {
  club:h.style.getPropertyValue('--club').trim().toLowerCase(),
  stripe:getComputedStyle(h).borderTopColor,
  crest:h.textContent+'|'+h.innerHTML.includes('crest-'),
  want:GCC8.ui&&JSON.parse(localStorage.getItem('gcc-save-v10')).state.userClub.c.toLowerCase(),
  overflow:document.documentElement.scrollWidth-innerWidth}}"""


STRIPES = """()=>{
  const h = document.querySelector('header');
  const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
  const p = sh?.querySelector('.gxi-paper');
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d');
  const rendered = (colour) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = colour;
    ctx.fillRect(0, 0, 1, 1);
    return [...ctx.getImageData(0, 0, 1, 1).data].slice(0, 3);
  };
  const read = (el) => {
    if (!el) return null;
    const c = getComputedStyle(el);
    return {color: c.borderTopColor, rgb: rendered(c.borderTopColor),
            width: c.borderTopWidth, style: c.borderTopStyle};
  };
  const save = JSON.parse(localStorage.getItem('gcc-save-v10'));
  const want = save.state.userClub.c;
  return {header: read(h), panel: read(p), want,
    expectedHeader: rendered(`oklch(from ${want} max(l, 0.58) c h)`),
    expectedPanel: rendered(`oklch(from ${want} min(l, 0.60) c h)`),
    fallbackHeader: rendered(`color-mix(in srgb, ${want} 50%, #f3efe5)`) };
}"""


NAV_FOCUS = """()=>{
  const d = document.activeElement;
  if (!d || d.tagName !== 'BUTTON' || !d.closest('header') || d.getAttribute('aria-current') !== 'page') return null;
  const c = getComputedStyle(d);
  return {shadow: c.boxShadow, outline: c.outline, focusVisible: d.matches(':focus-visible')};
}"""


def check_stripes(page, want_hex, label, panel=False):
    data = page.evaluate(STRIPES)
    assert data['want'].lower() == want_hex.lower(), (label, data)
    for surface, background in (('header', HEADER_BG), ('panel', PAPER_BG)):
        if surface == 'panel' and not panel:
            continue
        stripe = data[surface]
        assert stripe and stripe['width'] == '4px' and stripe['style'] == 'solid', (label, surface, stripe)
        # Rendered stripe must be the clamped club colour, not just any
        # colour that happens to clear 3:1 (allow 1/255 rounding per channel).
        expected = data['expectedHeader' if surface == 'header' else 'expectedPanel']
        assert all(abs(a - b) <= 1 for a, b in zip(stripe['rgb'], expected)), (
            label, surface, stripe, expected)
        ratio = contrast(stripe['rgb'], background)
        assert ratio >= 3, (label, surface, stripe, round(ratio, 2))
    # The no-relative-OKLCH fallback must also clear 3:1 on the header.
    fallback_ratio = contrast(data['fallbackHeader'], HEADER_BG)
    assert fallback_ratio >= 3, (label, data['fallbackHeader'], round(fallback_ratio, 2))
    return data


def check_selected_nav_focus(page):
    found = None
    for _ in range(15):
        page.keyboard.press('Tab')
        found = page.evaluate(NAV_FOCUS)
        if found:
            break
    assert found and found['focusVisible'], found
    shadow = found['shadow']
    assert 'inset' in shadow and 'rgb(62, 198, 224)' in shadow, found
    assert 'rgb(231, 168, 66)' in shadow and '5px' in shadow, found
    assert shadow.count('rgb(') >= 2, found

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    for width in (1280, 390, 320):
        page = b.new_page(viewport={'width': width, 'height': 900})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        seed(page)
        season = page.evaluate(HEAD)
        assert season['club'] == season['want'], season
        check_stripes(page, season['want'], width)
        if width == 1280:
            check_selected_nav_focus(page)
        assert season['overflow'] <= 0, (width, season)
        assert '2008 · Sydney Sixers' not in page.inner_text('body')
        enter(page)
        xi = page.evaluate(HEAD)
        assert (xi['club'], xi['stripe']) == (season['club'], season['stripe']), (season, xi)
        check_stripes(page, season['want'], width, panel=True)
        assert xi['overflow'] <= 0, (width, xi)
        text = page.evaluate("()=>document.getElementById('gcc-playing-xi').shadowRoot.textContent")
        assert 'MATCH SHEET' in text and 'TEAM SHEET' not in text and 'DESK' not in text
        assert not errors, errors
        page.close()

    # Every club, through the real save -> header -> Match Sheet path: both
    # stripes must clear 3:1 (header on raised surface, sheet on paper).
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    seed(page)
    clubs = page.evaluate("()=>GCC_DATA.clubs.map(c=>({name:c.name,c:c.c}))")
    assert len(clubs) == 36, clubs
    lowest = {'header': (99, None), 'panel': (99, None)}
    for club in clubs:
        page.evaluate(
            """colour=>{const d=JSON.parse(localStorage.getItem('gcc-save-v10'));
            d.state.userClub.c=colour;
            localStorage.setItem('gcc-save-v10',JSON.stringify(d))}""",
            club['c'],
        )
        page.reload(wait_until='domcontentloaded')
        page.get_by_role('button', name='Continue career', exact=True).click()
        page.wait_for_timeout(300)
        if page.evaluate("()=>GCC8.ui.view") != 'team':
            page.evaluate("()=>GCC8.dispatch('editXI')")
        page.wait_for_selector('#gcc-playing-xi')
        data = check_stripes(page, club['c'], club['name'], panel=True)
        for surface, background in (('header', HEADER_BG), ('panel', PAPER_BG)):
            ratio = contrast(data[surface]['rgb'], background)
            if ratio < lowest[surface][0]:
                lowest[surface] = (ratio, club['name'])
    print('stripe contrast lowest header %.2f (%s) panel %.2f (%s)' % (
        lowest['header'][0], lowest['header'][1],
        lowest['panel'][0], lowest['panel'][1]))
    page.close()

    FALLBACK = """()=>{
      const h = document.querySelector('header');
      const c = getComputedStyle(h);
      const p = h.querySelector('svg path[fill]');
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 1;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = c.borderTopColor;
      ctx.fillRect(0, 0, 1, 1);
      const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
      return {
        color: `rgb(${r}, ${g}, ${b})`, width: c.borderTopWidth, style: c.borderTopStyle,
        fill: p ? getComputedStyle(p).fill : null,
      };
    }"""
    for broken_colour in (None, 'notacolor'):
        page = b.new_page(viewport={'width': 1280, 'height': 900})
        seed(page, save_with_club_colour(broken_colour))
        fallback = page.evaluate(FALLBACK)
        assert fallback == {
            # Neutral --gcc-line-600 stripe lifted by max(l, 0.58); crest fill below is not.
            'color': 'rgb(102, 125, 150)', 'width': '4px', 'style': 'solid',
            'fill': 'rgb(58, 79, 102)',
        }, (broken_colour, fallback)
        page.close()

    CREST = """()=>{
      const h = document.querySelector('header');
      const svg = h.querySelector('svg');
      if (!svg) return null;
      const text = svg.querySelector('text');
      const band = svg.querySelector('g > polygon');
      const sheen = svg.querySelector('g > path');
      const outline = [...svg.querySelectorAll('path')].find(
        p => getComputedStyle(p).fill === 'none');
      return {
        abbr: text ? text.textContent : null,
        ink: text ? getComputedStyle(text).fill : null,
        body: getComputedStyle(svg.querySelector(':scope > path')).fill,
        band: band ? getComputedStyle(band).fill : null,
        sheen: sheen ? getComputedStyle(sheen).fill : null,
        outline: outline ? getComputedStyle(outline).stroke : null,
      };
    }"""
    # Rajasthan Royals #ea1a85 takes the dark-ink branch: black ink and the
    # dark overlay colours (light-branch overlays would be 0.14/0.18/0.26).
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    seed(page, save_with_club_colour('#ea1a85'))
    crest = page.evaluate(CREST)
    assert crest == {
        'abbr': 'SIX',
        'ink': 'rgb(0, 0, 0)',
        'body': 'rgb(234, 26, 133)',
        'band': 'rgba(12, 21, 28, 0.08)',
        'sheen': 'rgba(255, 255, 255, 0.55)',
        'outline': 'rgba(12, 21, 28, 0.22)',
    }, crest
    page.close()
    b.close()

srv.shutdown()
print('shell_1031 OK')
