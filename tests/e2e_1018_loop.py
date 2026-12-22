import pathlib
from playwright.sync_api import sync_playwright
html_path = pathlib.Path("releases/playable/GCC-Unified-10.18.html").resolve()
assert html_path.exists(), f"Missing {html_path}"
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()
    page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
    page.on("console", lambda msg: errors.append(f"CONSOLE_ERR: {msg.text}") if msg.type == "error" else None)
    page.goto(html_path.as_uri(), wait_until="domcontentloaded")
    page.wait_for_timeout(250)
    def snap():
        return page.evaluate("""() => ({
            view: window.GCC8?.ui?.view || null,
            lastRoute: window.GCCRoutes?.lastRoute || null,
            hasVm: Boolean(window.GCCRoutes?.sync()),
            visibleLabels: [...document.querySelectorAll('button')]
                .filter(b => b.offsetWidth || b.offsetHeight)
                .map(b => b.innerText.trim().replace(/\\s+/g, ' '))
                .filter(Boolean)
        })""")
    print("Start:", snap())
    for label in ["New career", "Meet the franchises", "Choose your club", "Inspect & Select", "Take Charge"]:
        if label == "Choose your club":
            page.get_by_role("button", name="Reveal All", exact=True).click()
        loc = page.get_by_role("button", name=label)
        if loc.count() > 0 and loc.first.is_visible():
            loc.first.click()
            page.wait_for_timeout(200)
            st = snap()
            print(f"After '{label}': view={st['view']} lastRoute={st['lastRoute']} hasVm={st['hasVm']} btns={st['visibleLabels'][-5:]}")
    skip_words = ("back", "how to play", "close", "clear", "reset", "pause", "1×", "2×", "4×", "reveal", "committed", "declined", "all wire")
    for hop in range(14):
        vis = page.evaluate("""() => {
            const btns = [...document.querySelectorAll('button')].filter(b => {
                if (!(b.offsetWidth || b.offsetHeight) || b.disabled) return false;
                const d = b.closest('dialog');
                return !d || d.open;
            });
            return btns.map((b, idx) => ({
                idx,
                text: b.innerText.trim().replace(/\\s+/g, ' '),
            })).filter(x => x.text.length > 0);
        }""")
        candidate = None
        for priority_kw in ("skip to end", "draft", "start season", "play", "matchday", "bowl", "bat", "surge", "confirm", "select", "enter", "continue", "next", "scorecard", "result"):
            for b in vis:
                low = b["text"].lower()
                if any(w in low for w in skip_words):
                    continue
                if priority_kw in low:
                    candidate = b
                    break
            if candidate:
                break
        if not candidate:
            for b in vis:
                if not any(w in b["text"].lower() for w in skip_words):
                    candidate = b
                    break
        if not candidate:
            break
        page.evaluate(f"""(i) => {{
            const btns = [...document.querySelectorAll('button')].filter(b => {{
                if (!(b.offsetWidth || b.offsetHeight) || b.disabled) return false;
                const d = b.closest('dialog');
                return !d || d.open;
            }});
            const nonEmpty = btns.filter(b => b.innerText.trim().length > 0);
            if (nonEmpty[i]) nonEmpty[i].click();
        }}""", candidate["idx"])
        page.wait_for_timeout(200)
        st = snap()
        print(f"Hop {hop+1} ('{candidate['text']}'): view={st['view']} lastRoute={st['lastRoute']} hasVm={st['hasVm']} btns={st['visibleLabels'][-5:]}")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(300)
    print("After reload:", snap())
    browser.close()
assert not errors, "Runtime errors detected:\n" + "\n".join(errors)
print("E2E walkthrough finished with zero console/page errors.")