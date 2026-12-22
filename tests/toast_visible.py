"""Real save-failure visibility and native-timer regressions; pass a build path for the negative control."""
import http.server
import json
import os
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
target = (root / (sys.argv[1] if len(sys.argv) > 1 else 'releases/playable/GCC-Unified-10.23.html')).resolve()
shots = Path(os.environ.get('TOAST_SHOTS', root / '.cache/toast-shots'))
shots.mkdir(parents=True, exist_ok=True)

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(target.read_bytes())

server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
failures = []

def native_wait(page, milliseconds):
    page.evaluate('ms => new Promise(resolve => window.setTimeout(resolve, ms))', milliseconds)

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
        for case, width in [('season', 1280), ('home', 1280), ('dialog', 1280), ('mobile', 320), ('dialog-after', 1280), ('no-popover', 1280)]:
            context = browser.new_context(viewport={'width': width, 'height': 1800 if width == 1280 else 700})
            page = context.new_page()
            if case == 'no-popover':
                # Behave like a browser without Popover support.
                page.add_init_script('''
                    delete HTMLElement.prototype.showPopover;
                    delete HTMLElement.prototype.hidePopover;
                    const matches = Element.prototype.matches;
                    Element.prototype.matches = function(selector) {
                        if (selector.includes(':popover-open')) throw new SyntaxError('unsupported selector');
                        return matches.call(this, selector);
                    };
                ''')
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('console', lambda message: print('CONSOLE:', message.text) if message.type == 'error' else None)
            try:
                page.goto(f'http://127.0.0.1:{server.server_port}/', wait_until='domcontentloaded')
                expect(page.get_by_role('button', name='New career', exact=True)).to_be_visible()
                fixture = json.loads((root / 'tests/fixtures/sav.json').read_text())
                page.evaluate('values => {localStorage.clear(); for (const [key,value] of Object.entries(values)) if(key !== "gcc-active-tab") localStorage.setItem(key,value)}', fixture)
                page.reload(wait_until='domcontentloaded')
                page.get_by_role('button', name='Continue career', exact=True).click()
                page.wait_for_function('() => GCC8.ui.view === "season"')
                if case in ('home', 'dialog', 'dialog-after', 'no-popover'):
                    page.get_by_role('button', name='Global Champions Cricket home', exact=True).click()
                    expect(page.get_by_role('button', name='Continue career', exact=True)).to_be_visible()
                if case == 'dialog':
                    page.get_by_role('button', name='How to play', exact=True).click()
                    expect(page.get_by_role('dialog')).to_be_visible()
                page.evaluate('() => GCC8_ENGINE_READ.flushSave()')
                page.evaluate('''() => {
                    const original = Storage.prototype.setItem;
                    Storage.prototype.setItem = function(key, value) {
                        if (this === localStorage && key === 'gcc-save-v10') throw new DOMException('Intentional regression-test quota failure', 'QuotaExceededError');
                        return original.call(this, key, value);
                    };
                }''')
                page.evaluate('() => GCC8_ENGINE_READ.saveAsync()')
                toast = page.locator('#toast')
                expect(toast).to_have_text("Progress isn't saving right now.")
                expect(toast).to_have_class('toast show')
                expect(toast).to_be_visible(timeout=1500)
                box = toast.bounding_box()
                assert box and box['width'] > 0 and box['height'] > 0, 'zero-size toast'
                assert box['x'] >= 0 and box['x'] + box['width'] <= width, f'toast overflows {width}px'
                assert toast.evaluate('''el => {
                    const r=el.getBoundingClientRect(), top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                    return top === el || el.contains(top);
                }'''), 'toast is not on top'
                assert toast.get_attribute('role') == 'status'
                assert toast.get_attribute('aria-live') == 'polite'
                if case == 'dialog':
                    assert toast.evaluate('el => !!el.closest("dialog[open]")'), 'toast is outside the modal and inert'
                else:
                    assert toast.evaluate('el => el.parentElement === document.body'), 'toast is inside hidden engine markup'
                print(f'PASS toast ({case}): visible {box["width"]:.0f}x{box["height"]:.0f}, on top, paused={page.evaluate("GCC8_CLOCK.paused")}')
                # The hide timer is a native 3.5s timer, so keep the pre-wait work
                # short (no screenshots) and leave plenty of margin before it fires.
                page.evaluate('() => GCC8_CLOCK.pause()')
                expect(toast).to_be_visible()
                native_wait(page, 1500)
                expect(toast).to_be_visible()
                expect(toast).not_to_be_visible(timeout=3000)
                assert toast.evaluate('el => el.parentElement === document.body'), 'expired toast not returned to body'
                print(f'PASS toast ({case}): hides after 3.5s while game is paused')
                # Capture the screenshot after the timing checks so image encoding
                # cannot eat into the 3.5s visibility window.
                page.evaluate('''() => GCC.toast("Progress isn't saving right now.")''')
                expect(toast).to_have_text("Progress isn't saving right now.")
                expect(toast).to_be_visible()
                page.screenshot(path=str(shots / f'toast-{case}.png'))
                if case == 'home':
                    page.evaluate("() => GCC.toast('First message')")
                    native_wait(page, 2000)
                    page.evaluate("() => GCC.toast('Replacement message')")
                    expect(toast).to_have_text('Replacement message')
                    expect(toast).to_be_visible()
                    # 2000ms + 1600ms clears the first toast's 3.5s deadline while
                    # leaving 1.9s of margin on the replacement's own 3.5s timer.
                    native_wait(page, 1600)
                    expect(toast).to_be_visible()
                    expect(toast).not_to_be_visible(timeout=3000)
                    print('PASS toast: replacement receives its own 3.5s timer')
                if case == 'dialog':
                    page.evaluate("() => GCC.toast('Dialog close test')")
                    expect(toast).to_be_visible()
                    page.get_by_role('dialog').get_by_role('button', name='Close', exact=True).click()
                    expect(toast).to_be_visible()
                    assert toast.evaluate('el => el.parentElement === document.body')
                    print('PASS toast: survives modal removal and returns to body')
                    page.evaluate("() => GCC.toast('After dialog close')")
                    expect(toast).to_have_text('After dialog close')
                    expect(toast).to_be_visible()
                    print('PASS toast: subsequent message after modal close')
                if case in ('dialog-after', 'no-popover'):
                    on_top = '''el => {
                        const r=el.getBoundingClientRect();
                        return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                    }'''
                    page.evaluate("() => GCC.toast('Toast first')")
                    page.get_by_role('button', name='How to play', exact=True).click()
                    expect(toast).to_be_visible()
                    assert toast.evaluate('el => !!el.closest("dialog[open]")'), 'later modal left the toast inert'
                    assert toast.evaluate(on_top), 'later modal covers the toast'
                    print(f'PASS toast ({case}): follows a dialog opened afterwards')
                    # Remove the host dialog and raise a toast in the same task.
                    page.evaluate("() => { document.querySelector('dialog[open]').remove(); GCC.toast('Host removed'); }")
                    expect(toast).to_have_text('Host removed')
                    expect(toast).to_be_visible()
                    page.evaluate("() => GCC.go('season')")
                    print(f'PASS toast ({case}): survives host removal and screen change')
                assert not errors, f'Unexpected page errors: {errors}'
            except Exception as error:
                failures.append(f'{case}: {error}')
                print('FAIL', failures[-1])
                print(page.locator('body').aria_snapshot()[:3000])
                page.screenshot(path=str(shots / f'failure-{case}.png'))
            finally:
                context.close()
        browser.close()
finally:
    server.shutdown()
assert not failures, '\n'.join(failures)
