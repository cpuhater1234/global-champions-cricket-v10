"""Regression checks for v10.35 detail defects (D1-D8).

Usage:
  python3 tests/defects_1035.py                         # checks GCC-Unified-10.35.html
  python3 tests/defects_1035.py releases/playable/GCC-Unified-10.34.html
"""
import json
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
HTML = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'releases/playable/GCC-Unified-10.35.html'
CHROMIUM = '/usr/bin/chromium'


def run_checks(html_path: Path):
    text = html_path.read_text(encoding='utf-8')
    failures = []

    def check(code, ok, detail):
        status = 'PASS' if ok else 'FAIL'
        print(f'[{status}] {code}: {detail}')
        if not ok:
            failures.append((code, detail))

    # D1: clubConfirm meta array must be joined with separator
    d1_src_ok = 'Array.isArray(e.meta)?e.meta.filter(Boolean).join(" · "):e.meta' in text
    check('D1-src', d1_src_ok, 'clubConfirm joins e.meta array with " · "')

    # D5: Season hub Ground & conditions deduplicates trait and weather label
    d5_src_ok = ('V.trim().toLowerCase()!==E.trim().toLowerCase()' in text) or ('arr.findIndex(y=>y.toLowerCase()===x.toLowerCase())===idx' in text)
    check('D5-src', d5_src_ok, 'Ground & conditions deduplicates identical trait/weather label')

    # D6: clubConfirm Back to Clubs uses ghost variant so only Take Charge is primary
    d6_src_ok = (
        'case"clubConfirm":return a.jsxs(a.Fragment,{children:[a.jsx(Y,{variant:"ghost",onClick:()=>t(),children:"Back to Clubs"}),a.jsx(Y,{variant:"primary"'
        in text
    )
    check('D6-src', d6_src_ok, 'clubConfirm Back to Clubs demoted to ghost variant')

    # D7: Result worm chart uses strokeDasharray + matching legend line swatches
    d7_src_ok = 'strokeDasharray:k===1?"6 3":void 0' in text and 'strokeDasharray:k===1?"5 3":void 0' in text
    check('D7-src', d7_src_ok, 'worm chart differentiates series by solid/dashed line + legend swatch')

    # Extract Shadow DOM Playing XI CSS directly from the HTML bundle for D8
    m_xi_css = re.search(r'window\.playingXiCSS=("(?:[^"\\]|\\.)*");', text)
    xi_css = json.loads(m_xi_css.group(1)) if m_xi_css else ''

    # Live browser checks at 1280px and 320px
    with sync_playwright() as p:
        launch_kw = {'executable_path': CHROMIUM} if Path(CHROMIUM).exists() else {}
        browser = p.chromium.launch(**launch_kw)
        page = browser.new_page(viewport={'width': 1280, 'height': 900})
        page.goto(html_path.as_uri(), wait_until='domcontentloaded')
        page.wait_for_timeout(1000)

        # Navigate Title -> Foundation -> Reveal -> Clubs -> clubConfirm
        page.locator('button:visible', has_text='New career').first.click()
        page.wait_for_timeout(400)
        page.locator('button:visible', has_text='Meet the franchises').first.click()
        page.wait_for_timeout(400)
        rev = page.locator('button:visible', has_text='Reveal All').first
        if rev.count():
            rev.click()
            page.wait_for_timeout(300)
        choose = page.locator('button:visible', has_text='Choose your club').first
        if choose.count():
            choose.click()
            page.wait_for_timeout(500)

        page.locator('button:visible', has_text='Inspect & Select').first.click()
        page.wait_for_timeout(400)

        dlg_info = page.evaluate("""() => {
          const takeBtn = [...document.querySelectorAll('button')].find(b => /Take Charge/i.test(b.innerText)); const dlg = takeBtn ? (takeBtn.closest('[role="dialog"], [role="alertdialog"], dialog') || takeBtn.parentElement?.parentElement) : null;
          if (!dlg) return null;
          const ps = [...dlg.querySelectorAll('p')].map(p => p.innerText.trim());
          const btns = [...dlg.querySelectorAll('button')].map(b => {
            const cs = getComputedStyle(b);
            return {
              text: b.innerText.trim(),
              bg: cs.backgroundColor,
              border: cs.borderTopColor,
              color: cs.color,
            };
          });
          return { ps, btns };
        }""")
        if dlg_info:
            meta_line = dlg_info['ps'][0] if dlg_info['ps'] else ''
            check(
                'D1-dom',
                (' · ' in meta_line) and (meta_line.count(' · ') >= 2),
                f'clubConfirm meta = {meta_line!r}',
            )
            back_btn = next((b for b in dlg_info['btns'] if 'Back to Clubs' in b['text']), None)
            take_btn = next((b for b in dlg_info['btns'] if 'Take Charge' in b['text']), None)
            check(
                'D6-dom',
                bool(back_btn and take_btn and back_btn['bg'] == 'rgba(0, 0, 0, 0)' and back_btn['bg'] != take_btn['bg']),
                f"Back bg={back_btn['bg'] if back_btn else None}, Take bg={take_btn['bg'] if take_btn else None}",
            )
        else:
            check('D1-dom', False, 'clubConfirm dialog not opened')
            check('D6-dom', False, 'clubConfirm dialog not opened')

        # Proceed to Signing Window for D4 (320px)
        take_loc = page.locator('button:visible', has_text='Take Charge').first
        if take_loc.count():
            take_loc.click()
            page.wait_for_timeout(600)
        page.set_viewport_size({'width': 320, 'height': 700})
        page.wait_for_timeout(300)
        d4 = page.evaluate("""() => {
          const rail = document.querySelector('[aria-label="Signing window progress"]');
          if (!rail) return null;
          return [...rail.children].map(el => {
            const st = el.querySelector('strong');
            const er = el.getBoundingClientRect();
            const sr = st ? st.getBoundingClientRect() : null;
            return {
              text: st ? st.innerText.trim() : '',
              boxW: Math.round(er.width),
              overflow: st ? (st.scrollWidth > st.clientWidth + 0.5 || sr.right > er.right + 0.5) : true,
            };
          });
        }""")
        if d4:
            all_ok = len(d4) == 5 and all((not x['overflow']) for x in d4)
            check('D4-dom', all_ok, f'320px day rail = {d4}')
        else:
            check('D4-dom', False, 'signing window day rail not found')

        # D2 & D3 CSS computed geometry check at 320px
        d2_css = page.evaluate("""() => {
          const probe = document.createElement('div');
          probe.className = '_liveSidesGrid_16eew_426';
          probe.innerHTML = `<div class="_liveSideRow_16eew_433"><div class="_liveSideInfo_16eew_454"><div><div class="_liveSideName_16eew_461"><span>Adelaide Strikers Long Name</span><span>Batting</span></div></div></div><strong class="_scoreNumHero_16eew_411">184/7</strong></div>`;
          probe.style.width = '280px';
          document.body.appendChild(probe);
          const pr = probe.getBoundingClientRect();
          const row = probe.querySelector('._liveSideRow_16eew_433');
          const rr = row.getBoundingClientRect();
          const name = probe.querySelector('._liveSideName_16eew_461');
          const nr = name.getBoundingClientRect();
          const score = probe.querySelector('._scoreNumHero_16eew_411');
          const sr = score.getBoundingClientRect();
          const overlaps = !(sr.left >= nr.right - 0.5 || sr.top >= nr.bottom - 0.5 || sr.right <= nr.left + 0.5 || sr.bottom <= nr.top + 0.5);
          const spills = rr.right > pr.right + 0.5;
          probe.remove();
          return { gridW: Math.round(pr.width), rowW: Math.round(rr.width), spills, overlaps };
        }""")
        check('D2-dom', (not d2_css['spills']) and (not d2_css['overlaps']), f'320px live match card probe = {d2_css}')

        d3_css = page.evaluate("""() => {
          const hdr = document.createElement('div');
          hdr.className = '_header_188f9_47';
          hdr.style.width = '280px';
          hdr.innerHTML = `<span class="_titleGroup_188f9_62"><span>Regular season complete — Grand Final qualification confirmed</span></span><span>MA Chidambaram Stadium, Chennai</span>`;
          document.body.appendChild(hdr);
          const hr = hdr.getBoundingClientRect();
          const t = hdr.children[0].getBoundingClientRect();
          const m = hdr.children[1].getBoundingClientRect();
          const overlaps = !(m.left >= t.right - 0.5 || m.top >= t.bottom - 0.5 || m.right <= t.left + 0.5 || m.bottom <= t.top + 0.5);
          const overflow = hdr.scrollWidth > hdr.clientWidth + 0.5 || t.right > hr.right + 0.5 || m.right > hr.right + 0.5;
          const wraps = getComputedStyle(hdr).flexWrap;
          const titleWrap = getComputedStyle(hdr.children[0]).whiteSpace;
          hdr.remove();
          return { wraps, overlaps, overflow, titleWrap };
        }""")
        check('D3-dom', (not d3_css['overlaps']) and (not d3_css['overflow']) and d3_css['wraps'] == 'wrap' and d3_css['titleWrap'] == 'normal', f'320px long-title header probe = {d3_css}')

        # D8: Geometric 6px dot inside Shadow DOM at both 1280px and 320px
        d8_results = {}
        for w in (1280, 320):
            page.set_viewport_size({'width': w, 'height': 900})
            page.wait_for_timeout(150)
            res = page.evaluate("""(cssText) => {
              const host = document.createElement('div');
              const root = host.attachShadow({ mode: 'open' });
              const style = document.createElement('style');
              style.textContent = cssText;
              const el = document.createElement('span');
              el.className = 'gxi-tag gxi-tone-positive';
              el.textContent = 'IN FORM';
              root.append(style, el);
              document.body.appendChild(host);
              const cs = getComputedStyle(el);
              const before = getComputedStyle(el, '::before');
              const out = {
                display: cs.display,
                alignItems: cs.alignItems,
                content: before.content,
                width: before.width,
                height: before.height,
                borderRadius: before.borderRadius,
              };
              host.remove();
              return out;
            }""", xi_css)
            d8_results[w] = res
        d8_ok = all(
            r['display'] == 'inline-flex'
            and r['alignItems'] == 'center'
            and r['content'] in ('""', "''")
            and r['width'] == '6px'
            and r['height'] == '6px'
            and r['borderRadius'] == '50%'
            for r in d8_results.values()
        )
        check('D8-dom', d8_ok, f'In form dot geometry = {d8_results}')

        # D16: voluntary offseason release, end to end on synthetic fixture.
        save = (ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8')
        ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
        rel = ctx.new_page()
        errors = []
        rel.on('pageerror', lambda e: errors.append(str(e)))
        rel.goto(html_path.as_uri(), wait_until='domcontentloaded')
        rel.wait_for_timeout(600)
        rel.evaluate("x=>{localStorage.clear();for(const[k,v]of Object.entries(JSON.parse(x)))if(k!='gcc-active-tab')localStorage.setItem(k,v)}", save)
        rel.reload(wait_until='domcontentloaded')
        rel.wait_for_timeout(800)
        rel.locator('button:visible', has_text='Continue career').first.click()
        rel.wait_for_timeout(600)
        for label in ('Enter Finals', 'Play Semi-Finals', 'Start Match', 'Skip to Result',
                      'Advance to Grand Final', 'Watch Grand Final', 'Start Match',
                      'Skip to Result', 'Season Review', 'Start Offseason', 'Manage squad'):
            loc = rel.locator('button:visible', has_text=label)
            if loc.count():
                loc.first.click()
                rel.wait_for_timeout(900)
        release_btns = rel.locator('button:visible', has_text='Release')
        before = release_btns.count()
        check('D16-manage', before == 15, f'Manage squad Release buttons = {before}')
        if before:
            release_btns.first.click()
            rel.wait_for_timeout(700)
            confirm = rel.locator('button:visible', has_text='Release player')
            if not confirm.count():
                confirm = rel.locator('button:visible', has_text='Confirm release')
            check('D16-confirm', confirm.count() > 0, f'release confirm buttons = {confirm.count()}')
            if confirm.count():
                confirm.first.click()
                rel.wait_for_timeout(900)
        after = rel.locator('button:visible', has_text='Release').count()
        check('D16-release', after == 14, f'Release buttons after release = {after}')
        rel.reload(wait_until='domcontentloaded')
        rel.wait_for_timeout(800)
        cont = rel.locator('button:visible', has_text='Continue career')
        if cont.count():
            cont.first.click()
            rel.wait_for_timeout(900)
        persisted = rel.locator('button:visible', has_text='Release').count()
        body = rel.evaluate("() => document.body.innerText")
        check('D16-persist', persisted == 14 or '14 returning' in body or '1 squad spots open' in body,
              f'after reload Release buttons = {persisted}, returning text present = {"14 returning" in body}')
        check('D16-errors', not errors, f'page errors = {errors}')
        ctx.close()

        browser.close()

    print(f'\nTarget: {html_path.name} — {len(failures)} failure(s).')
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(run_checks(HTML))
