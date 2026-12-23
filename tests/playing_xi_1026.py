from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server
import json
import threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "releases" / "playable" / "GCC-Unified-10.26.html"
SAVE = (ROOT / "tests" / "fixtures" / "sav.json").read_text(encoding="utf-8")

target = GAME


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(target.read_bytes())


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}/"


def metrics(page):
    return page.evaluate(
        """() => {
          const host = document.getElementById('gcc-playing-xi');
          const sh = host?.shadowRoot;
          const root = sh?.querySelector('.gccPlayingXiHost');
          const screen = sh?.querySelector('[data-screen="playing-xi"]');
          const rect = screen?.getBoundingClientRect();
          const buttons = sh ? [...sh.querySelectorAll('button')].filter(b => {
            const r = b.getBoundingClientRect();
            return r.width > 0 && r.height > 0;
          }) : [];
          const sizes = buttons.map(b => {
            const r = b.getBoundingClientRect();
            return { label: (b.getAttribute('aria-label') || b.textContent || '').trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height) };
          });
          return {
            host: !!host, shadow: !!sh, root: !!root, screen: !!screen,
            rect: rect ? [rect.x, rect.y, rect.width, rect.height].map(Math.round) : null,
            buttons: buttons.length,
            minH: sizes.length ? Math.min(...sizes.map(s => s.h)) : null,
            minW: sizes.length ? Math.min(...sizes.map(s => s.w)) : null,
            small: sizes.filter(s => s.h < 44 || s.w < 44),
            bodyScrollW: document.body.scrollWidth,
            docScrollW: document.documentElement.scrollWidth,
            docScrollH: document.documentElement.scrollHeight,
            innerW: innerWidth, innerH: innerHeight,
            dataset: root ? { ...root.dataset } : null,
            text: screen?.innerText || '',
            benchRows: sh?.querySelectorAll('[data-bench-player-id]').length ?? 0,
            xiRows: sh?.querySelectorAll('[data-xi-slot]').length ?? 0,
          };
        }"""
    )


def form_and_cta(page):
    return page.evaluate(
        """() => {
          const sh = document.getElementById('gcc-playing-xi').shadowRoot;
          const visible = el => !!el && el.getClientRects().length > 0 && getComputedStyle(el).display !== 'none';
          const rows = [...sh.querySelectorAll('[data-xi-slot]')].map(row => ({
            slot: row.dataset.xiSlot,
            narrow: visible(row.querySelector('[data-form-tag="narrow"]')),
            column: visible(row.querySelector('[data-form-tag="column"]')),
            visibleCount: [...row.querySelectorAll('[data-form-tag]')].filter(visible).length,
          }));
          const cta = sh.querySelector('[data-focus-key="confirm-xi"]');
          const arrow = cta?.querySelector('svg');
          const label = cta?.querySelector('span');
          const centre = el => { const r = el.getBoundingClientRect(); return r.top + r.height / 2; };
          return {
            rows,
            cta: cta && arrow && label ? {
              label: label.textContent.trim(),
              display: getComputedStyle(cta).display,
              arrowPosition: getComputedStyle(arrow).position,
              centreDelta: Math.abs(centre(arrow) - centre(label)),
            } : null,
          };
        }"""
    )


def name_segments(page):
    return page.evaluate(
        """() => {
          const sh = document.getElementById('gcc-playing-xi').shadowRoot;
          return [...sh.querySelectorAll('[data-xi-slot]')].map(row => {
            const nameEl = row.querySelector('.gxi-name');
            const node = nameEl.firstChild;
            const text = node.textContent;
            const segments = [];
            let index = 0;
            for (const part of text.split(/([\\s-]+)/)) {
              if (part && !/^[\\s-]+$/.test(part)) {
                const range = document.createRange();
                range.setStart(node, index);
                range.setEnd(node, index + part.length);
                const rects = [...range.getClientRects()];
                segments.push({ part, rects: rects.length, right: rects.length ? Math.max(...rects.map(r => r.right)) : null });
              }
              index += part.length;
            }
            const actions = row.querySelector('.gxi-actions');
            return {
              slot: row.dataset.xiSlot, name: text, segments,
              scrollW: nameEl.scrollWidth, clientW: nameEl.clientWidth,
              nameRight: nameEl.getBoundingClientRect().right,
              actionsLeft: actions ? actions.getBoundingClientRect().left : null,
            };
          });
        }"""
    )


def active_key(page):
    return page.evaluate(
        """() => {
          const a = document.getElementById('gcc-playing-xi')?.shadowRoot?.activeElement;
          return a ? { key: a.dataset?.focusKey || null, action: a.dataset?.action || null, disabled: !!a.disabled } : null;
        }"""
    )


def state(page):
    return page.evaluate(
        """() => {
          const s = GCC.state;
          return { xi: s.xi.slice(), order: s.battingOrder.slice(), pending: s.pendingSwapIn,
            bench: s.teams[s.userClub.abbr].filter(id => !s.xi.includes(id)),
            modal: GCC8.ui.modal, view: GCC8.ui.view, teamReturn: GCC8.ui.teamReturn,
            problem: GCC8.read.xiProblem() };
        }"""
    )


def seed(page):
    page.goto(URL, wait_until="domcontentloaded")
    page.evaluate(
        """values => {
          localStorage.clear();
          for (const [k, v] of Object.entries(values)) if (k !== 'gcc-active-tab') localStorage.setItem(k, v);
        }""",
        json.loads(SAVE),
    )
    page.reload(wait_until="domcontentloaded")
    page.get_by_role("button", name="Continue career", exact=True).click()
    page.wait_for_function("() => GCC8.ui.view === 'season'")


def enter_team(page):
    page.evaluate("() => GCC8.dispatch('editXI')")
    page.wait_for_selector("#gcc-playing-xi")
    page.wait_for_timeout(350)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=__import__("os").environ.get("CHROMIUM"), args=["--no-sandbox"])
    errors = []

    def new_page(width=1280, height=900):
        page = browser.new_page(viewport={"width": width, "height": height})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(10000)
        return page

    # Desktop sheet and responsive checks
    page = new_page()
    seed(page)
    enter_team(page)
    m = metrics(page)
    assert m["host"] and m["shadow"] and m["screen"], m
    assert m["dataset"]["xiContext"] == "mid-season", m["dataset"]
    assert m["dataset"]["xiCount"] == "11", m["dataset"]
    assert m["xiRows"] == 11 and m["benchRows"] == 4, (m["xiRows"], m["benchRows"])
    assert "Matthew Hayden" in m["text"] and "Brett Lee" in m["text"], m["text"][:400]
    assert m["rect"][1] + m["rect"][3] <= 900, m["rect"]
    assert m["docScrollH"] <= 900, m["docScrollH"]
    assert m["bodyScrollW"] <= m["innerW"], (m["bodyScrollW"], m["innerW"])
    assert m["minH"] >= 44 and m["minW"] >= 44, m["small"]

    # v10.26 polish: no club-name repeat in eyebrow, form/keeper copy said once,
    # no ellipsis truncation in sheet text at desktop width
    assert "TEAM SHEET" in m["text"] and m["text"].count("Sydney Sixers") == 0, m["text"][:300]
    assert "…" not in m["text"], [line for line in m["text"].splitlines() if "…" in line]
    assert m["text"].count("SEARCHING FOR FORM") <= 1, m["text"]
    assert m["text"].count("takes the gloves") + m["text"].count("keeps (keeping") <= 1, m["text"]

    # Review fixes: at xl exactly one visible form tag per row (the FORM
    # column, narrow tag hidden); CTA arrow centred on its label
    fc = form_and_cta(page)
    assert fc["rows"] and all(r["visibleCount"] == 1 and r["column"] and not r["narrow"] for r in fc["rows"]), fc["rows"]
    assert fc["cta"] and fc["cta"]["display"] == "flex" and fc["cta"]["arrowPosition"] == "static", fc["cta"]
    assert fc["cta"]["centreDelta"] <= 2, fc["cta"]

    for width in (320, 375, 390, 1024):
        page.set_viewport_size({"width": width, "height": 844})
        page.wait_for_timeout(200)
        r = metrics(page)
        assert r["bodyScrollW"] <= width and r["docScrollW"] <= width, (width, r["bodyScrollW"], r["docScrollW"])
        assert r["rect"][0] + r["rect"][2] <= width, (width, r["rect"])
        assert not r["small"], (width, r["small"])
        clipped = page.evaluate("""() => [...document.getElementById('gcc-playing-xi').shadowRoot.querySelectorAll('.gxi-name')]
          .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.textContent)""")
        assert not clipped, (width, clipped)
        if width in (320, 390, 1024):
            # Below xl the narrow form tag is visible and the FORM column is not
            fc = form_and_cta(page)
            assert fc["rows"] and all(r["narrow"] and not r["column"] for r in fc["rows"]), (width, fc["rows"])
        if width == 320:
            # Every name segment (split on spaces/hyphens) sits on one line,
            # names do not overflow or run under the order controls
            for row in name_segments(page):
                assert all(s["rects"] == 1 for s in row["segments"]), row
                assert row["scrollW"] <= row["clientW"] + 1, row
                assert row["actionsLeft"] is None or row["nameRight"] <= row["actionsLeft"] + 1, row
                assert row["actionsLeft"] is None or all(
                    s["right"] is None or s["right"] <= row["actionsLeft"] + 1 for s in row["segments"]
                ), row
            fc = form_and_cta(page)
            assert fc["cta"] and fc["cta"]["centreDelta"] <= 2, fc["cta"]
    page.set_viewport_size({"width": 1280, "height": 900})
    page.wait_for_timeout(200)

    # Pending swap: outgoing XI becomes replace targets, CTA is disabled
    page.locator('button[data-focus-key="bench-swap-21"]').click()
    page.wait_for_timeout(300)
    s = state(page)
    assert s["pending"] == 21, s
    assert page.locator('button[data-focus-key="banner-cancel-swap"]').count() == 1
    assert page.evaluate("""() => [...document.getElementById('gcc-playing-xi').shadowRoot.querySelectorAll('button')]
      .filter(b => b.textContent.trim() === 'Cancel Swap').length""") == 1
    assert page.evaluate("""() => document.querySelector('#gcc-playing-xi').shadowRoot.querySelector('[data-focus-key="confirm-xi"]').disabled""")
    assert page.locator('button[data-action="REPLACE_XI"]').count() == 11
    assert (active_key(page) or {}).get("action") == "REPLACE_XI", active_key(page)

    page.locator('button[data-action="REPLACE_XI"]').first.click()
    page.wait_for_timeout(300)
    s = state(page)
    assert s["pending"] is None and 21 in s["xi"] and 16 in s["bench"], s
    assert (active_key(page) or {}).get("key") == "xi-player-21", active_key(page)

    # Batting order move keeps focus and survives a reload
    first = s["order"][0]
    page.locator(f'button[data-focus-key="move-down-{first}"]').click()
    page.wait_for_timeout(300)
    moved = state(page)["order"]
    assert moved[0] != first and moved[1] == first, moved
    assert (active_key(page) or {}).get("key") == f"move-down-{first}", active_key(page)
    page.wait_for_timeout(900)
    page.reload(wait_until="domcontentloaded")
    page.get_by_role("button", name="Continue career", exact=True).click()
    page.wait_for_function("() => ['season', 'team'].includes(GCC8.ui.view)")
    assert page.evaluate("() => GCC.state.battingOrder.slice()") == moved
    if page.evaluate("() => GCC8.ui.view") != "team":
        enter_team(page)

    # Remove and re-add
    second = state(page)["order"][1]
    page.locator(f'button[data-focus-key="remove-{second}"]').click()
    page.wait_for_timeout(300)
    assert second in state(page)["bench"], state(page)
    assert (active_key(page) or {}).get("key") == f"bench-player-{second}", active_key(page)
    page.locator(f'button[data-focus-key="bench-pick-{second}"]').click()
    page.wait_for_timeout(300)
    assert second in state(page)["xi"], state(page)

    # Team analysis and player dossier open through named engine commands
    page.locator('button[data-focus-key="team-analysis"]').click()
    page.wait_for_timeout(400)
    assert page.evaluate("() => GCC8.ui.modal") == "teamAnalysis"
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    assert page.evaluate("() => GCC8.ui.modal") is None
    assert (active_key(page) or {}).get("key") == "team-analysis", active_key(page)

    xi_id = state(page)["order"][0]
    page.locator(f'button[data-focus-key="xi-player-{xi_id}"]').click()
    page.wait_for_timeout(400)
    modal = page.evaluate("() => GCC8.ui.modal")
    assert modal == "player", modal
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    assert (active_key(page) or {}).get("key") == f"xi-player-{xi_id}", active_key(page)

    # Clear then auto-pick
    page.locator('button[data-focus-key="clear-xi"]').click()
    page.wait_for_timeout(400)
    assert state(page)["xi"] == [], state(page)
    assert page.evaluate("""() => document.querySelector('#gcc-playing-xi').shadowRoot.querySelector('[data-focus-key="confirm-xi"]').disabled""")
    page.locator('button[data-focus-key="auto-pick"]').click()
    page.wait_for_timeout(600)
    s = state(page)
    assert len(s["xi"]) == 11 and s["problem"] == "", s

    # Lodge returns to matchday
    page.locator('button[data-focus-key="confirm-xi"]').click()
    page.wait_for_timeout(700)
    assert page.evaluate("() => [GCC8.ui.view, GCC8.ui.seasonTab]") == ["season", "matchday"]
    page.close()

    # Injury blocker and finals return path
    page = new_page()
    seed(page)
    injured = page.evaluate(
        """() => {
          const s = GCC.state, id = s.xi[0];
          s.dynasty.injuries[id] = { status: 'OUT', roundsLeft: 2, type: 'Hamstring' };
          GCC8.render(true);
          return id;
        }"""
    )
    assert page.evaluate("() => GCC8.dispatch('postSeason')")
    page.wait_for_timeout(700)
    assert page.evaluate("() => [GCC8.ui.view, GCC8.ui.teamReturn, GCC.state.finals.stage]") == ["team", "finals", "ready"]
    page.wait_for_selector("#gcc-playing-xi")
    page.wait_for_timeout(350)
    m = metrics(page)
    assert m["dataset"]["xiReturn"] == "@09", m["dataset"]
    assert page.locator("[role=alert]").count() >= 1
    assert page.evaluate("""() => document.querySelector('#gcc-playing-xi').shadowRoot.querySelector('[data-focus-key="confirm-xi"]').disabled""")
    page.locator('button[data-focus-key="auto-pick"]').click()
    page.wait_for_timeout(600)
    assert page.evaluate("() => GCC8.read.xiProblem()") == ""
    cta = page.evaluate("""() => document.querySelector('#gcc-playing-xi').shadowRoot.querySelector('[data-focus-key="confirm-xi"]').textContent.trim()""")
    assert "Return to finals" in cta, cta
    page.locator('button[data-focus-key="confirm-xi"]').click()
    page.wait_for_timeout(700)
    assert page.evaluate("() => [GCC8.ui.view, GCC8.ui.teamReturn, GCC.state.finals.stage]") == ["finals", "finals", "ready"]
    page.close()

    # Keyboard focus ring follows the 3px gold guardrail
    page = new_page()
    seed(page)
    enter_team(page)
    page.locator('button[data-focus-key="team-analysis"]').focus()
    page.keyboard.press("Tab")
    ring = page.evaluate(
        """() => {
          const a = document.getElementById('gcc-playing-xi').shadowRoot.activeElement;
          const cs = getComputedStyle(a);
          return { key: a.dataset.focusKey, width: cs.outlineWidth, style: cs.outlineStyle, color: cs.outlineColor };
        }"""
    )
    assert ring["width"] == "3px" and ring["style"] == "solid" and ring["color"] == "rgb(231, 168, 66)", ring
    page.close()

    assert not errors, errors
    browser.close()

print("Playing XI 10.26 checks passed")
