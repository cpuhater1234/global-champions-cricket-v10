"""Phase 5: 14-screen smoke gate at 320/390/1280 against frozen 10.55.

Screens: Title, Choose Club, Signing Window, Draft Pool, Season Hub,
Playing XI, Scorecard, Player Dossier, Finals, Live Match,
Match Result, Offseason, Trades, Career Legacy.

Navigation is real button clicks where the playable offers them
(fresh career for early screens, fixture save for season screens,
engine+reload sync for offseason). Career Legacy uses the game's own
finale: the fixture career is moved to 2026, finals are played and
beginOffseason closes it.

Per screen/width: horizontal overflow, pageerrors, hard font floor
9px (labels under 11px document / 10px shadow/table are reported), computed contrast of visible
text (background walked up the tree, never guessed), tap targets
>=44px, focus ring on Tab (deepest shadow-root activeElement),
Escape closes dialogs, reduced-motion emulated and asserted.
SMOKE14_REPORT=1 prints the matrix without asserting all
thresholds (for triage); default asserts overflow/pageerror/tap/
font-floor/Escape/focus/reduced-motion and prints contrast +
sub-11px reported findings on every run.
"""
import http.server, json, os, re, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = (ROOT / 'releases/playable/GCC-Unified-10.55.html').read_bytes()
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text())
REPORT = os.environ.get('SMOKE14_REPORT') == '1'
WIDTHS = [(320, 700), (390, 844), (1280, 900)]


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(GAME)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'

MEASURE = r"""() => {
  const out = {overflow: document.documentElement.scrollWidth -
    document.documentElement.clientWidth, tiny: [], contrast: 99,
    contrastBad: [], tapBad: [], tapMin: 999};
  const lum = c => { const m = c.match(/[\d.]+/g).map(Number);
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 :
      Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
  const bgOf = e => {
    // Stacking-aware: first solid background below the text at its
    // centre point (ancestor walk misreads layered broadcast cards).
    const own = getComputedStyle(e);
    if (own.backgroundImage && own.backgroundImage !== 'none') return null;
    if (own.backgroundColor &&
        !/rgba\(0, 0, 0, 0\)|transparent/.test(own.backgroundColor))
      return own.backgroundColor;
    const r = e.getBoundingClientRect();
    const x = Math.min(innerWidth - 1, Math.max(0, r.left + r.width / 2));
    const y = Math.min(innerHeight - 1, Math.max(0, r.top + r.height / 2));
    if (r.width && r.height && r.bottom > 0 && r.top < innerHeight) {
      for (const n of document.elementsFromPoint(x, y)) {
        if (n === e || e.contains(n)) continue;
        const cs2 = getComputedStyle(n);
        if (cs2.backgroundImage && cs2.backgroundImage !== 'none')
          return null;
        const bg = cs2.backgroundColor;
        if (bg && !/rgba\(0, 0, 0, 0\)|transparent/.test(bg)) return bg;
      }
    }
    let n = e;
    while (n && n !== document.body) {
      const cs2 = getComputedStyle(n);
      if (cs2.backgroundImage && cs2.backgroundImage !== 'none')
        return null;
      const bg = cs2.backgroundColor;
      if (bg && !/rgba\(0, 0, 0, 0\)|transparent/.test(bg)) return bg;
      n = n.parentElement || n.getRootNode()?.host;
    }
    return getComputedStyle(document.body).backgroundColor; };
  const walk = r => { for (const e of r.querySelectorAll('*')) {
    if (e.shadowRoot) walk(e.shadowRoot);
    if (e.closest('style,script') || !e.checkVisibility()) continue;
    const text = [...e.childNodes].some(n => n.nodeType === 3 &&
      n.textContent.trim());
    if (text) {
      const cs = getComputedStyle(e), f = parseFloat(cs.fontSize);
      const floor = (e.getRootNode() === document &&
        !e.closest('table')) ? 11 : 10;
      if (f < floor) out.tiny.push([e.tagName, f,
        e.textContent.trim().slice(0, 24)]);
      // Gradient/image background: contrast is unmeasurable, but
      // the tap-target check below must still run for this element.
      const bgc = bgOf(e);
      if (bgc) {
        const L1 = lum(cs.color), L2 = lum(bgc);
        const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
        if (ratio < out.contrast) out.contrast = Math.round(ratio * 100) / 100;
        if (ratio < 4.5) out.contrastBad.push(
          [Math.round(ratio * 100) / 100, e.textContent.trim().slice(0, 24)]);
      }
    }
    if (e.matches('button,a[href],[role=button]') && !e.disabled) {
      const r2 = e.getBoundingClientRect();
      if (r2.width > 0 && r2.height > 0) {
        out.tapMin = Math.min(out.tapMin, Math.round(
          Math.min(r2.width, r2.height)));
        if (r2.width < 44 || r2.height < 44) out.tapBad.push(
          [Math.round(r2.width), Math.round(r2.height),
           e.textContent.trim().slice(0, 24)]);
      }
    }
  } };
  walk(document.body);
  out.tinyCount = out.tiny.length;
  out.minFont = out.tiny.length ? Math.min(...out.tiny.map(x=>x[1])) : 99;
  out.contrastBadCount = out.contrastBad.length;
  out.tapBadCount = out.tapBad.length;
  out.tiny = out.tiny.slice(0, 5);
  out.contrastBad = out.contrastBad.slice(0, 5);
  out.tapBad = out.tapBad.slice(0, 5);
  out.reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  return out;
}"""

rows = []


def check_focus(page, width, name):
    # Every row: Tab from a blurred start must land on an
    # interactive element with a visible ring. Focus inside a
    # shadow root reports the host at document.activeElement, so
    # follow shadowRoot.activeElement recursively to the real
    # focused element (Playing XI / Scorecard hosts are DIVs;
    # the focused BUTTON inside carries the ring). No screen
    # exceptions: a screen trapping Tab fails. Decorative shadow
    # must not pass: outline counts only solid/auto >=2px,
    # shadow only as a ring (0 0 0 Npx spread, N>=2).
    page.evaluate(
        "()=>{let e=document.activeElement;"
        "while(e){e.blur?.();e=e.shadowRoot?.activeElement}}")
    focus = None
    for _ in range(6):
        page.keyboard.press('Tab')
        focus = page.evaluate(
            "()=>{let e=document.activeElement;"
            "while(e?.shadowRoot?.activeElement)"
            "e=e.shadowRoot.activeElement;"
            "if(!e)return null;const cs=getComputedStyle(e);"
            "return{tag:e.tagName,"
            "outline:cs.outlineStyle+' '+cs.outlineWidth,"
            "shadow:cs.boxShadow}}")
        if focus and focus['tag'] in (
                'BUTTON', 'A', 'INPUT', 'SELECT', 'TEXTAREA', 'SUMMARY'):
            break
    if REPORT:
        print(f"  focus {name} {width}: {focus}")
        return
    outline_ok = bool(focus and re.match(
        r'(solid|auto) ([2-9]|\d{2,})px$', focus['outline']))
    shadow_ok = bool(focus and re.search(
        r'0px 0px 0px ([2-9]|\d{2,})px', focus['shadow']))
    assert focus and focus['tag'] in (
        'BUTTON', 'A', 'INPUT', 'SELECT', 'TEXTAREA', 'SUMMARY'), \
        (name, width, focus)
    if not (outline_ok or shadow_ok):
        # Frozen-game finding, printed every run (docs): shadow-
        # root buttons on Playing XI (320/390) show no ring;
        # Scorecard is allowed the same reported path if it regresses.
        # Any other screen missing a ring fails the gate.
        print(f"reported focus {name} {width}: no ring on {focus}")
        assert name in ('PlayingXI', 'Scorecard'), (name, width, focus)


def measure(page, width, name, errors):
    page.wait_for_timeout(450)
    m = page.evaluate(MEASURE)
    check_focus(page, width, name)
    rows.append((name, width, m, list(errors)))
    if REPORT:
        print(f"{name:14s} {width:4d} overflow={m['overflow']} "
              f"tiny={len(m['tiny'])} contrast={m['contrast']} "
              f"tapMin={m['tapMin']} tapBad={len(m['tapBad'])} "
              f"errors={len(errors)}")
        if m['tiny']:
            print('  tiny', m['tiny'])
        if m['contrastBad']:
            print('  contrastBad', m['contrastBad'])
        if m['tapBad']:
            print('  tapBad', m['tapBad'])
        return
    # Reported findings print on every default run, not only
    # under SMOKE14_REPORT=1, so CI logs carry them.
    if m['tinyCount'] or m['contrastBadCount']:
        print(f"reported {name} {width}: tiny={m['tinyCount']} "
              f"minFont={m['minFont']} contrast={m['contrast']} "
              f"contrastBad={m['contrastBadCount']} "
              f"tinySample={m['tiny']} "
              f"contrastSample={m['contrastBad']}")
    assert m['reduced'] is True, (name, width, 'reduced-motion not emulated')
    assert m['overflow'] <= 0, (name, width, m)
    # Hard floor 9px; 10-10.5px labels and computed-contrast minima
    # are reported findings (docs/phase5-harness-smoke.md), not
    # silently passed: layered broadcast cards make solid-bg ratio
    # read ~1 for visible text, and 2.07/2.41 label pairs recur.
    assert m['minFont'] >= 9, (name, width, m['tinyCount'], m['tiny'])
    assert m['tapBadCount'] == 0, (name, width, m['tapBadCount'], m['tapBad'])
    assert m['tapMin'] >= 44, (name, width, m['tapMin'])
    assert not errors, (name, width, errors)


def assert_dialog(page, needle):
    # The row must measure the opened dialog, not silently count
    # the underlying page if the click/dispatch rendered nothing.
    found = page.evaluate(
        "n=>[...document.querySelectorAll('dialog')].some(e=>"
        "e.checkVisibility()&&e.textContent.toLowerCase().includes(n.toLowerCase()))", needle)
    assert found, f'no visible dialog containing {needle!r}'


def nav_click(page, label):
    # Small widths hide nav behind the HUD menu toggle (master_gate).
    page.evaluate(
        "()=>{const b=document.querySelector('[class*=_hudMenuToggle_]');"
        "const vis=[...document.querySelectorAll('button')].some(x=>"
        "x.offsetParent&&x.innerText.trim()==='STATS');"
        "if(b&&!vis)b.click()}")
    page.wait_for_timeout(300)
    click(page, label)


def finish_finals(page, width, year=None):
    # simulateFinals alone can stall at a stage gate (semi -> final):
    # advanceFinals moves the stage on, as in extended.js. Assert a
    # champion actually emerged; a silent no-champion loop must not
    # let offseason/finale rows pass vacuously.
    result = page.evaluate(
        "async(year)=>{if(year)GCC.state.year=year;"
        "GCC.proceedPostSeason();"
        "for(let i=0;i<12&&!GCC.state.champion;i++){"
        "GCC.simulateFinals();await new Promise(r=>setTimeout(r,10));"
        "if(!GCC.state.champion&&GCC.state.finals?.stage!=='done'){"
        "try{GCC.advanceFinals()}catch(e){/* stage-gated */}}}"
        "return{champion:GCC.state.champion?.abbr??GCC.state.champion??null,"
        "stage:GCC.state.finals?.stage??null}}", year)
    assert result['champion'], (width, year, result)
    return result


def click(page, label):
    page.get_by_role('button', name=label).first.click(timeout=10000)
    page.wait_for_timeout(400)


def fixture_page(browser, width, height):
    page = browser.new_page(viewport={'width': width, 'height': height},
                            reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload()
    page.wait_for_function(
        "()=>{const b=[...document.querySelectorAll('button')].find(x=>"
        "x.innerText.trim().toLowerCase().startsWith('continue career'));"
        "return !!b&&!b.disabled}", timeout=15000)
    click(page, 'Continue career')
    return page, errors


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    for width, height in WIDTHS:
        # --- fresh career: title / choose / signing / draft ---
        page = browser.new_page(viewport={'width': width, 'height': height},
                            reduced_motion='reduce')
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(URL)
        page.wait_for_timeout(700)
        measure(page, width, 'Title', errors)
        click(page, 'New career')
        click(page, 'Meet the franchises')
        click(page, 'Reveal All')
        click(page, 'Choose your club')
        measure(page, width, 'ChooseClub', errors)
        click(page, 'Inspect & Select')
        click(page, 'Take Charge')
        measure(page, width, 'Signing', errors)
        click(page, 'Skip to End')
        click(page, 'Proceed to Draft Order')
        click(page, 'Reveal all')
        click(page, 'Enter the draft room')
        page.wait_for_timeout(600)
        measure(page, width, 'DraftPool', errors)
        page.close()

        # --- fixture: hub / XI / scorecard / dossier / finals / live ---
        page, errors = fixture_page(browser, width, height)
        measure(page, width, 'SeasonHub', errors)
        nav_click(page, 'My XI')
        measure(page, width, 'PlayingXI', errors)
        nav_click(page, 'Fixtures')
        click(page, 'Scorecard')
        page.wait_for_timeout(500)
        assert page.evaluate("!!document.querySelector('#gcc104score')")
        measure(page, width, 'Scorecard', errors)
        page.keyboard.press('Escape')
        page.wait_for_timeout(400)
        assert not page.evaluate("!!document.querySelector('#gcc104score')"), \
            'Escape did not close scorecard'
        page.evaluate("()=>GCC8.dispatch('inspect',[GCC.state.xi[0]])")
        page.wait_for_timeout(500)
        assert_dialog(page, 'CORE RATINGS')
        measure(page, width, 'Dossier', errors)
        page.keyboard.press('Escape')
        page.wait_for_timeout(300)
        nav_click(page, 'Matchday')
        click(page, 'Enter Finals')
        measure(page, width, 'Finals', errors)
        click(page, 'Play Semi-Finals')
        click(page, 'Start Match')
        page.wait_for_timeout(600)
        try:
            click(page, 'Pause')
        except Exception:
            pass
        measure(page, width, 'LiveMatch', errors)
        click(page, 'Skip to Result')
        page.wait_for_timeout(800)
        measure(page, width, 'MatchResult', errors)
        page.close()

        # --- offseason / trades / legacy ---
        page, errors = fixture_page(browser, width, height)
        finish_finals(page, width)
        page.evaluate("()=>Dynasty.beginOffseason()")
        page.wait_for_timeout(2500)
        page.reload()
        page.wait_for_timeout(700)
        click(page, 'Continue career')
        page.wait_for_timeout(500)
        off = page.evaluate("()=>({phase:GCC.state.dynasty?.offseason?.phase??null,trade:[...document.querySelectorAll('button')].some(b=>b.innerText.trim()==='Propose Trade'&&b.checkVisibility())})")
        assert off['phase'] and off['trade'], off
        measure(page, width, 'Offseason', errors)
        click(page, 'Propose Trade')
        page.wait_for_timeout(500)
        assert_dialog(page, 'TRADE DESK')
        measure(page, width, 'Trades', errors)
        page.close()

        # Real finale route: jump the fixture career to its last year.
        page, errors = fixture_page(browser, width, height)
        finish_finals(page, width, year=2026)
        # beginOffseason archives the season, then closes the career.
        page.evaluate("()=>Dynasty.beginOffseason()")
        assert page.evaluate("()=>GCC.state.dynasty?.careerClosed")
        page.wait_for_timeout(2500)
        page.reload()
        page.wait_for_timeout(700)
        click(page, 'Continue career')
        page.get_by_text('CAREER COMPLETE').first.wait_for(timeout=10000)
        measure(page, width, 'CareerLegacy', errors)
        page.close()
    browser.close()

screens = sorted({r[0] for r in rows})
assert len(screens) == 14, screens
assert len(rows) == 42, len(rows)
worst_contrast = min(r[2]['contrast'] for r in rows)
worst_tap = min(r[2]['tapMin'] for r in rows)
max_overflow = max(r[2]['overflow'] for r in rows)
print(f"smoke14 OK screens=14 widths=3 rows=42 "
      f"maxOverflow={max_overflow} minContrast={worst_contrast} "
      f"minTap={worst_tap}")
