"""v10.49 phone layout and advisory regressions, served over local HTTP."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.49.html'
SAVE = json.loads((ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(encoding='utf-8'))
SHOTS_DIR = ROOT / 'docs' / 'visual-10.49'
SAVE_SHOTS = os.environ.get('SAVE_SHOTS') == '1'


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


def click(page, label):
    return page.evaluate(
        """text => {
          const button = [...document.querySelectorAll('button')]
            .find(item => item.checkVisibility() &&
              item.innerText.trim().toLowerCase() === text);
          if (!button) return false;
          button.click();
          return true;
        }""",
        label.lower(),
    )


server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
failures = []

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=os.environ.get('CHROMIUM'),
            args=['--no-sandbox'],
        )
        for width in (320, 360, 390, 393, 412, 430, 1280):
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
                expect(page.get_by_role('button', name='Continue career', exact=True)).to_be_visible()
                page.get_by_role('button', name='Continue career', exact=True).click()
                page.wait_for_function("() => GCC8.ui.view === 'season'")

                if width != 1280:
                    page.evaluate(
                        """() => {
                          const menu = document.querySelector('[class*=_hudMenuToggle_]');
                          if (menu && ![...document.querySelectorAll('button')]
                              .some(button => button.checkVisibility() &&
                                button.innerText.trim() === 'FIXTURES')) menu.click();
                        }"""
                    )
                assert click(page, 'fixtures'), (width, 'Fixtures navigation missing')
                page.wait_for_function(
                    "() => [...document.querySelectorAll('[class*=_wireBadge_]')].some(e => e.checkVisibility())"
                )
                badges = page.evaluate(
                    """() => [...document.querySelectorAll('[class*=_wireBadge_]')]
                      .filter(item => item.checkVisibility())
                      .map(item => {
                        const rect = item.getBoundingClientRect();
                        const clippingAncestors = [];
                        for (let ancestor = item.parentElement; ancestor;
                             ancestor = ancestor.parentElement) {
                          const overflowX = getComputedStyle(ancestor).overflowX;
                          if (overflowX === 'hidden' || overflowX === 'clip') {
                            const bounds = ancestor.getBoundingClientRect();
                            clippingAncestors.push({
                              overflowX,
                              left: bounds.left,
                              right: bounds.right,
                            });
                          }
                        }
                        return {
                          text: item.textContent.trim(),
                          whiteSpace: getComputedStyle(item).whiteSpace,
                          x: rect.x,
                          right: rect.right,
                          scrollWidth: item.scrollWidth,
                          clientWidth: item.clientWidth,
                          clippingAncestors,
                        };
                      })"""
                )
                assert badges, (width, 'no fixture result badges')
                assert all(
                    ancestor['left'] <= item['x'] + 1 and
                    item['right'] <= ancestor['right'] + 1
                    for item in badges for ancestor in item['clippingAncestors']
                ), (width, 'fixture result badge extends past an overflow-clipping ancestor', badges)
                expected_white_space = 'normal' if width <= 429 else 'nowrap'
                assert all(item['whiteSpace'] == expected_white_space for item in badges), (
                    width, 'fixture badge wrapping changed unexpectedly', badges
                )
                assert all(item['x'] >= 0 and item['right'] <= width for item in badges), (
                    width, 'fixture result label clipped at viewport edge', badges
                )
                if width <= 429:
                    assert all(item['scrollWidth'] <= item['clientWidth'] + 1 for item in badges), (
                        width, 'fixture result text is clipped inside its badge', badges
                    )
                assert page.evaluate('() => document.documentElement.scrollWidth') <= width, (
                    width, 'horizontal page overflow'
                )

                # Force the shared toast directly; do not rely on draft ordering or a save failure.
                page.evaluate("() => GCC.toast('Forced 10.49 toast placement')")
                toast = page.locator('#toast')
                expect(toast).to_have_text('Forced 10.49 toast placement')
                expect(toast).to_be_visible()
                metrics = page.evaluate(
                    """() => {
                      const toast = document.querySelector('#toast');
                      const box = toast.getBoundingClientRect();
                      const header = [...document.querySelectorAll('header')]
                        .find(item => item.checkVisibility() &&
                          item.getBoundingClientRect().height > 0);
                      const headerBox = header?.getBoundingClientRect();
                      const center = document.elementFromPoint(
                        box.x + box.width / 2, box.y + box.height / 2);
                      return {
                        top: box.top,
                        bottom: box.bottom,
                        headerBottom: headerBox?.bottom ?? 0,
                        onTop: center === toast || toast.contains(center),
                        cssBottom: getComputedStyle(toast).bottom,
                        cssTop: getComputedStyle(toast).top,
                        cssLeft: getComputedStyle(toast).left,
                        cssRight: getComputedStyle(toast).right,
                        scrollWidth: document.documentElement.scrollWidth,
                      };
                    }"""
                )
                assert metrics['onTop'], (width, 'toast is not tappable on top', metrics)
                if width <= 560:
                    assert metrics['top'] > metrics['headerBottom'], (
                        width, 'toast overlaps the header', metrics
                    )
                    assert metrics['bottom'] <= 844 - 96, (
                        width, 'toast overlaps the bottom navigation reserve', metrics
                    )
                    assert metrics['cssBottom'].startswith('96px'), (
                        width, 'mobile toast does not respect the navigation/safe-area offset', metrics
                    )
                else:
                    assert metrics['cssTop'] == '16px', (width, 'wide toast position changed', metrics)
                    assert metrics['cssLeft'] == '16px' and metrics['cssRight'] == '16px', (
                        width, 'wide toast position changed', metrics
                    )
                assert metrics['scrollWidth'] <= width, (width, 'toast causes horizontal overflow', metrics)
                assert not errors, (width, 'unexpected page errors', errors)

                if width == 1280:
                    # The historic rail test covered this pass-through branch,
                    # where option count is short although 20 overs are covered.
                    branches = page.evaluate("""() => {
                      const original = GCC8.read.xiAdvisory;
                      try {
                        GCC8.read.xiAdvisory = () =>
                          'Emergency XI advisory: only 5 bowling options covering 18 overs. The match can proceed.';
                        const a = window.GCCPlayingXI
                          .buildPlayingXIViewModel().pitchRail.advisoryWarnings;
                        GCC8.read.xiAdvisory = () =>
                          'Emergency XI advisory: only 4 bowling options covering 20 overs. The match can proceed.';
                        const b = window.GCCPlayingXI
                          .buildPlayingXIViewModel().pitchRail.advisoryWarnings;
                        return {a, b};
                      } finally {
                        GCC8.read.xiAdvisory = original;
                      }
                    }""")
                    assert any('5 bowling options covering 18 overs' in item
                               for item in branches['a']), (width, branches)
                    assert any('4 bowling options covering 20 overs' in item
                               for item in branches['b']), (width, branches)

                if SAVE_SHOTS and width <= 430:
                    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(SHOTS_DIR / f'fixtures-toast-{width}x844.png'))
                print(f'PASS v10.49 mobile layout ({width}px)')
            except Exception as error:
                failures.append(f'{width}px: {error}')
                print('FAIL', failures[-1])
            finally:
                page.close()
        # Safe-area term must exist in source CSS (computed style resolves env() away).
        css = (ROOT / 'src' / 'styles' / 'shell1049.css').read_text(encoding='utf-8')
        assert 'env(safe-area-inset-bottom, 0px)' in css, 'safe-area inset term missing from shell1049.css'
        assert 'calc(96px + env(safe-area-inset-bottom, 0px))' in css, css
        # Regression: scrolled How to play dialog footer must not sit under toast.
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        try:
            page.goto(f'http://127.0.0.1:{server.server_port}/', wait_until='domcontentloaded')
            page.get_by_role('button', name='How to play', exact=True).click()
            page.wait_for_timeout(300)
            page.evaluate("() => { const d = document.querySelector('dialog[open]'); d.scrollTop = d.scrollHeight; }")
            page.evaluate("() => GCC.toast('save warning')")
            toast = page.locator('#toast')
            expect(toast).to_have_text('save warning')
            expect(toast).to_be_visible()
            page.wait_for_timeout(150)
            overlap = page.evaluate('''() => {
              const t = document.querySelector('#toast').getBoundingClientRect();
              const f = document.querySelector('dialog[open] footer').getBoundingClientRect();
              return {toastBottom: t.bottom, toastWidth: t.width, toastHeight: t.height,
                      footerTop: f.top, overlap: t.bottom - f.top};
            }''')
            assert overlap['toastWidth'] > 0 and overlap['toastHeight'] > 0, (
                'toast not rendered before dialog clearance check', overlap)
            assert overlap['overlap'] <= 0, ('toast overlaps dialog footer', overlap)
            print('PASS v10.49 toast clears dialog footer', overlap)
        finally:
            page.close()
        browser.close()
finally:
    server.shutdown()

assert not failures, '\n'.join(failures)
print('visual_1049 OK')
