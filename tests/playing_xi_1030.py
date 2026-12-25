from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.32.html'
SAVE = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')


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


def seed(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
        json.loads(SAVE),
    )
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")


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


def open_analysis(page):
    page.locator('button[data-focus-key="team-analysis"]').click()
    page.wait_for_function("()=>GCC8.ui.modal==='teamAnalysis'")
    page.wait_for_timeout(300)


def close_analysis(page):
    page.keyboard.press('Escape')
    page.wait_for_function("()=>GCC8.ui.modal===null")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    seed(page)
    enter(page)

    # Focus is still restored when it was genuinely lost (body/host/container).
    open_analysis(page)
    close_analysis(page)
    page.wait_for_function(
        "()=>document.getElementById('gcc-playing-xi')?.shadowRoot?.activeElement?.dataset?.focusKey==='team-analysis'",
        timeout=5000,
    )
    state = page.evaluate(FOCUS)
    assert state['shadowKey'] == 'team-analysis', state

    # Close dialog, press Tab immediately, and ensure focus stays where the
    # user put it after all retry timers have elapsed.
    open_analysis(page)
    close_analysis(page)
    page.keyboard.press('Tab')
    # Tab must move focus off the opener; wait for that state rather than
    # racing the restore retries with a fixed sleep.
    page.wait_for_function(
        "()=>document.getElementById('gcc-playing-xi')?.shadowRoot?.activeElement?.dataset?.focusKey!=='team-analysis'",
        timeout=5000,
    )
    target = page.evaluate("""()=>{
      const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
      const a = sh?.activeElement || null;
      const d = document.activeElement || null;
      window.__p2TabTarget = a || d;
      return {
        docTag: d?.tagName || null,
        docId: d?.id || null,
        shadowKey: a?.dataset?.focusKey || null,
        shadowTag: a?.tagName || null,
      };
    }""")
    assert target['shadowKey'] != 'team-analysis', target
    assert target['shadowKey'] or target['docTag'] == 'BUTTON', target
    page.wait_for_timeout(600)
    stayed = page.evaluate("""()=>{
      const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
      const a = sh?.activeElement || null;
      const d = document.activeElement || null;
      return {
        same: (a || d) === window.__p2TabTarget,
        docTag: d?.tagName || null,
        docId: d?.id || null,
        shadowKey: a?.dataset?.focusKey || null,
      };
    }""")
    assert stayed['same'] is True, (target, stayed)
    assert stayed['shadowKey'] != 'team-analysis', stayed

    # Regression (CI flake): Escape and Tab back-to-back, with no wait in
    # between. Depending on scheduling the Tab is either in-dialog
    # navigation (then close restores the opener) or lands after close
    # (then it tabs onward from the restored opener). Either interleaving
    # must end with focus on a real sheet control, never lost to the
    # host/body and never hanging waiting for a state that cannot occur:
    # the opener is the first tabbable control in the sheet, so a Tab
    # processed before restoration used to land back on it and the
    # wait for focus to move off the opener timed out.
    open_analysis(page)
    page.keyboard.press('Escape')
    page.keyboard.press('Tab')
    page.wait_for_function("()=>GCC8.ui.modal===null")
    page.wait_for_timeout(700)
    settled = page.evaluate(FOCUS)
    assert settled['shadowKey'], settled
    page.evaluate(
        "()=>{const sh=document.getElementById('gcc-playing-xi')?.shadowRoot;"
        "window.__p2SettledTarget=sh?.activeElement||document.activeElement;}"
    )
    page.wait_for_timeout(600)
    still = page.evaluate("""()=>{
      const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
      const a = sh?.activeElement || null;
      return {
        same: (a || document.activeElement) === window.__p2SettledTarget,
        shadowKey: a?.dataset?.focusKey || null,
      };
    }""")
    assert still['same'] is True, (settled, still)

    # Backward Tab moves to a control outside the shadow root (the shell nav).
    # The old shadowRoot.activeElement === null check mistook this for lost
    # focus and stole it back to the opener; it must stay on the shell control.
    open_analysis(page)
    close_analysis(page)
    page.keyboard.press('Shift+Tab')
    page.wait_for_function(
        "()=>{const d=document.activeElement;const sh=document.getElementById('gcc-playing-xi')?.shadowRoot;"
        "return d?.tagName==='BUTTON' && !sh?.activeElement;}",
        timeout=5000,
    )
    outside = page.evaluate("""()=>{
      const d = document.activeElement || null;
      const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
      window.__p2OutsideTarget = d;
      return {
        tag: d?.tagName || null,
        shadowKey: sh?.activeElement?.dataset?.focusKey || null,
        insideSheet: Boolean(d && document.getElementById('gcc-playing-xi')?.contains(d)),
      };
    }""")
    assert outside['tag'] == 'BUTTON' and outside['shadowKey'] is None and not outside['insideSheet'], outside
    page.wait_for_timeout(600)
    stayed_outside = page.evaluate("""()=>{
      const d = document.activeElement || null;
      const sh = document.getElementById('gcc-playing-xi')?.shadowRoot;
      return {
        same: d === window.__p2OutsideTarget,
        tag: d?.tagName || null,
        shadowKey: sh?.activeElement?.dataset?.focusKey || null,
      };
    }""")
    assert stayed_outside['same'] is True, (outside, stayed_outside)
    assert stayed_outside['shadowKey'] is None, stayed_outside

    page.close()
    b.close()

srv.shutdown()
print('playing_xi_1030 OK')
