"""v10.32 interaction: rating anchors, hit targets, dialog focus return without focus()."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "releases/playable/GCC-Unified-10.32.html"
SAVE = (ROOT / "tests/fixtures/sav.json").read_text(encoding="utf-8")
HTML = GAME.read_text(encoding="utf-8")

assert 'r>=90?"elite"' in HTML and 'r>=90?"gold"' not in HTML
assert "--gcc-rating-elite: #3ec6e0" in HTML
assert "gcc-scale-label" in HTML and "Bar colour: gold" not in HTML
assert 'badgeIcon:"stumps"' in HTML
assert "Ny={elite:He.tierGold,good:He.tierGreen,fair:He.tierPaper,low:He.tierMuted}" in HTML


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html;charset=utf-8")
        self.end_headers()
        self.wfile.write(GAME.read_bytes())


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto(URL, wait_until="domcontentloaded")
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
        json.loads(SAVE),
    )
    page.reload(wait_until="domcontentloaded")
    page.get_by_role("button", name="Continue career", exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.evaluate("()=>GCC8.dispatch('editXI')")
    page.wait_for_selector("#gcc-playing-xi")
    page.wait_for_function("()=>document.getElementById('gcc-playing-xi')?.shadowRoot?.querySelector('[data-focus-key=\"team-analysis\"]')")

    sizes = page.evaluate(
        """()=>{
      const sh=document.getElementById('gcc-playing-xi')?.shadowRoot;
      return [...sh.querySelectorAll('button')].map(b=>{
        const r=b.getBoundingClientRect();
        return {key:b.dataset.focusKey,w:r.width,h:r.height};
      }).filter(b=>b.w>0&&b.h>0);
    }"""
    )
    assert sizes and all(s["w"] >= 44 and s["h"] >= 44 for s in sizes), sizes

    # Open via real pointer click so focus moves into the dialog
    page.locator('#gcc-playing-xi [data-focus-key="team-analysis"]').click()
    page.wait_for_selector('[data-dialog="teamAnalysis"]')
    entered = page.evaluate("() => !!document.querySelector('[data-dialog=\"teamAnalysis\"]')?.contains(document.activeElement)")
    assert entered, "focus did not enter teamAnalysis dialog"

    # Ticks share the bar scale (value / 99) and labels do not collide
    for width in (1280, 320):
        page.set_viewport_size({"width": width, "height": 800})
        page.wait_for_function("w=>innerWidth===w && document.querySelectorAll('[data-dialog=\"teamAnalysis\"] .gcc-scale-head').length===4", arg=width)
        boxes = page.eval_on_selector_all(
            '[data-dialog="teamAnalysis"] .gcc-scale-head',
            "hs=>hs.map(h=>[...h.children].map(c=>{const r=c.getBoundingClientRect();return [r.left,r.right]}))",
        )
        assert len(boxes) == 4, boxes
        for row in boxes:
            assert all(a[1] < b[0] for a, b in zip(row, row[1:])), (width, row)
        off = page.evaluate(
            """()=>{const d=document.querySelector('[data-dialog="teamAnalysis"]');
              const t=d.querySelector('[class*="_track_"]'), box=t.getBoundingClientRect();
              return [65,80,90].map(v=>{const r=d.querySelector(`.gcc-scale-label[data-tick="${v}"]`).getBoundingClientRect();
                return Math.abs((r.left+r.right)/2-(box.left+t.clientLeft+t.clientWidth*v/99))})}"""
        )
        assert max(off) <= 1.5, (width, off)
    page.set_viewport_size({"width": 1280, "height": 800})

    # Escape only — test must NOT call focus() afterward
    page.keyboard.press("Escape")
    page.wait_for_function("()=>!document.querySelector('[data-dialog=\"teamAnalysis\"]') && document.getElementById('gcc-playing-xi')?.shadowRoot?.activeElement?.dataset?.focusKey==='team-analysis'")

    active = page.evaluate(
        """()=>{
      const sh=document.getElementById('gcc-playing-xi')?.shadowRoot;
      const a = sh && sh.activeElement;
      return { key: a && a.dataset ? a.dataset.focusKey : null, tag: a ? a.tagName : null };
    }"""
    )
    assert active["key"] == "team-analysis", active

    page.close()
    browser.close()

print("interaction_1032: ok")
