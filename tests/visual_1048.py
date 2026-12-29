"""v10.48 Bolt visual pass regression checks.

Verifies at 1280x900, 390x844, and 320x700 against REAL computed backgrounds:
- Zero horizontal overflow and zero page errors
- Choose Club cream-paper blurb (aside._franchiseDetail_ p._muted_) clears
  >=4.5:1 on its real computed background; dark _franchiseCard_ / _franchiseHead_
  muted text stays untouched at rgb(172, 182, 182) (>=4.5:1)
- Signing Window DECLINED count uses var(--gcc-alert-on-paper) with no
  !important and clears >=4.5:1 on its real computed background
- Every visible Draft Room hexMarkDetail badge (including the /15 Squad Balance
  badge) clears >=4.5:1 against its real computed background
- Every clickable Draft Room player-name button computes >=44px tall
  (count derived dynamically from the DOM)
- Explicit 11px shell floor classes compute >=11px (Playing XI shadow-root
  10px meta intentionally exempted)
- Fixture Scorecard buttons right-align to each row's inner right edge
- Locked 10.41 xiAdvisory() string appears verbatim on both the Season Hub
  brief and the Playing XI rail (single keeper advisory, no duplicate)
- Real four-option XI bowling advisory reaches the Playing XI rail
- Literal ' +' suffix removed from Match Sheet KEEPER row; Next match callout
  restored showing GCC8.nextCommitment()
- Optional: set SAVE_SHOTS=1 to write screenshots to docs/visual-10.48/
"""
from pathlib import Path
import json
import os
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.48.html'
URL = GAME.resolve().as_uri()
SAVE = json.loads((ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(encoding='utf-8'))
SHOTS_DIR = ROOT / 'docs' / 'visual-10.48'
SAVE_SHOTS = os.environ.get('SAVE_SHOTS') == '1'
if SAVE_SHOTS:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)


def parse_rgb(s):
    return [float(x) for x in re.findall(r'[\d.]+', s)][:3]


def lum(rgb_str):
    lin = []
    for v in parse_rgb(rgb_str):
        c = v / 255.0
        lin.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(fg, bg):
    la, lb = sorted([lum(fg), lum(bg)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


EFF_BG_JS = """el => {
  let cur = el;
  while (cur) {
    const bg = getComputedStyle(cur).backgroundColor;
    const m = bg && bg.match(/rgba?\\(([^)]+)\\)/);
    if (m) {
      const parts = m[1].split(',').map(x => parseFloat(x.trim()));
      const alpha = parts.length >= 4 ? parts[3] : 1;
      if (alpha > 0.9) return bg;
    }
    cur = cur.parentElement;
  }
  return getComputedStyle(document.body).backgroundColor;
}"""


def click(page, prefix):
    ok = page.evaluate(
        """n=>{const b=[...document.querySelectorAll('button')]
        .find(x=>x.offsetParent&&x.innerText.trim().toLowerCase().startsWith(n));
        if(b){b.click();return true}return false}""",
        prefix.lower(),
    )
    page.wait_for_timeout(450)
    return ok


def wait_for_ready_button(page, prefix):
    page.wait_for_function(
        """n => {
          const ready = window.GCC8?.read?.storageReady;
          if (typeof ready !== 'function' || !ready()) return false;
          return [...document.querySelectorAll('button')].some(b =>
            b.checkVisibility() &&
            b.innerText.trim().toLowerCase().startsWith(n) &&
            !b.disabled);
        }""",
        arg=prefix.lower(),
        timeout=15000,
    )


def assert_font_floor(page, selector, width, screen):
    sizes = page.evaluate(
        """s => [...document.querySelectorAll(s)]
          .filter(e => e.checkVisibility())
          .map(e => parseFloat(getComputedStyle(e).fontSize))""",
        selector,
    )
    assert sizes, (width, screen, selector, 'no visible elements')
    assert min(sizes) >= 11, (width, screen, selector, sizes)


def open_menu(page):
    page.evaluate(
        """()=>{const b=document.querySelector('[class*=_hudMenuToggle_]');
        const vis=[...document.querySelectorAll('button')]
        .some(x=>x.offsetParent&&x.innerText.trim()==='FIXTURES');
        if(b&&!vis)b.click()}"""
    )
    page.wait_for_timeout(300)


def maybe_shot(page, name):
    if SAVE_SHOTS:
        page.screenshot(path=str(SHOTS_DIR / name), full_page=False)


KEEPER_WALK = """()=>{const out=[];const walk=r=>{
  for(const e of r.querySelectorAll('*')){
    if(e.shadowRoot)walk(e.shadowRoot);
    if(e.checkVisibility()&&e.children.length===0&&
       /specialist (wicket)?keeper|Emergency XI advisory|Keeper advisory/i
       .test(e.textContent))out.push(e.textContent.trim())}};
  walk(document.body);return out}"""


with sync_playwright() as p:
    exe = os.environ.get('CHROMIUM')
    browser = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])

    # 1) New-career pre-season screens
    for w, h in [(1280, 900), (320, 700)]:
        page = browser.new_page(viewport={'width': w, 'height': h})
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(URL, wait_until='domcontentloaded')
        wait_for_ready_button(page, 'new career')

        # Title 11px floor checks
        for sel in ['div[class*=_careerStatus_]', 'span[class*=_mastheadSub_]']:
            assert_font_floor(page, sel, w, 'title')
        maybe_shot(page, f'title-{w}x{h}.png')

        # Choose Club
        assert click(page, 'new career'), (w, 'new career')
        assert click(page, 'meet the franchises'), (w, 'meet the franchises')
        assert click(page, 'reveal all'), (w, 'reveal all')
        assert page.evaluate('()=>document.documentElement.scrollWidth') <= w, (w, 'choose club overflow')

        paper_blurbs = page.evaluate(f"""()=>{{
          const effBg = {EFF_BG_JS};
          return [...document.querySelectorAll('aside[class*=_franchiseDetail_] p[class*=_muted_]')]
            .filter(e=>e.checkVisibility())
            .map(e=>({{fg:getComputedStyle(e).color, bg:effBg(e), text:e.textContent.trim().slice(0,40)}}));
        }}""")
        assert paper_blurbs, (w, 'no Choose Club paper blurb found')
        for item in paper_blurbs:
            ratio = contrast(item['fg'], item['bg'])
            assert ratio >= 4.5, (w, 'Choose Club paper blurb contrast', item, ratio)

        # Assert dark _franchiseCard_ / _franchiseHead_ muted text stayed untouched
        dark_muted = page.evaluate(f"""()=>{{
          const effBg = {EFF_BG_JS};
          return [...document.querySelectorAll('[class*=_franchiseCard_] [class*=_muted_], [class*=_franchiseHead_] [class*=_muted_]')]
            .filter(e=>e.checkVisibility())
            .map(e=>({{fg:getComputedStyle(e).color, bg:effBg(e)}}));
        }}""")
        assert dark_muted, (w, 'no dark Choose Club muted elements found')
        for item in dark_muted:
            assert item['fg'] == 'rgb(172, 182, 182)', (w, 'dark muted text was altered', item)
            assert contrast(item['fg'], item['bg']) >= 4.5, (w, 'dark muted contrast', item)

        for sel in ['span[class*=_traitPill_]', 'span[class*=_condBand_]']:
            assert_font_floor(page, sel, w, 'choose club')
        maybe_shot(page, f'choose-club-{w}x{h}.png')

        # Signing Window
        assert click(page, 'choose your club'), (w, 'choose your club')
        assert click(page, 'inspect & select'), (w, 'inspect & select')
        assert click(page, 'take charge'), (w, 'take charge')
        page.wait_for_timeout(500)
        assert page.evaluate('()=>document.documentElement.scrollWidth') <= w, (w, 'signing window overflow')

        declined = page.evaluate(f"""()=>{{
          const effBg = {EFF_BG_JS};
          const el=[...document.querySelectorAll('strong[class*=_statBoxValue_]')]
            .find(e=>e.checkVisibility()&&(e.getAttribute('style')||'').includes('gcc-alert-on-paper'));
          return el?{{fg:getComputedStyle(el).color, bg:effBg(el), style:el.getAttribute('style')}}:null;
        }}""")
        assert declined, (w, 'DECLINED statBoxValue with --gcc-alert-on-paper not found')
        assert contrast(declined['fg'], declined['bg']) >= 4.5, (w, 'DECLINED contrast', declined)

        assert_font_floor(
            page, 'span[class*=_statBoxLabel_]', w, 'signing window'
        )
        maybe_shot(page, f'signing-window-{w}x{h}.png')

        # Draft Room
        assert click(page, 'skip to end'), (w, 'skip to end')
        assert click(page, 'proceed to draft order'), (w, 'proceed to draft order')
        assert click(page, 'reveal all'), (w, 'reveal all')
        assert click(page, 'enter the draft room'), (w, 'enter the draft room')
        page.wait_for_timeout(600)
        assert page.evaluate('()=>document.documentElement.scrollWidth') <= w, (w, 'draft room overflow')

        crests = page.evaluate(f"""()=>{{
          const effBg = {EFF_BG_JS};
          return [...document.querySelectorAll('span[class*=_hexMarkDetail_]')]
            .filter(e=>e.checkVisibility())
            .map(e=>({{fg:getComputedStyle(e).color, bg:effBg(e), text:e.textContent.trim()}}));
        }}""")
        assert crests, (w, 'no hexMarkDetail badges found')
        for c in crests:
            ratio = contrast(c['fg'], c['bg'])
            assert ratio >= 4.5, (w, 'hexMarkDetail contrast', c, ratio)
        if w == 1280:
            assert any('/15' in c['text'] for c in crests), ('0/15 badge not checked', crests)

        assert_font_floor(page, 'span[class*=_coverageLabel_]', w, 'draft room')

        rows = page.evaluate("""()=>[...document.querySelectorAll('button[class*=_inspectBtn_]')]
          .filter(e=>e.checkVisibility())
          .map(e=>Math.round(e.getBoundingClientRect().height))""")
        assert len(rows) > 0, (w, 'no Draft Room _inspectBtn_ rows found')
        assert min(rows) >= 44, (w, f'{sum(1 for x in rows if x < 44)}/{len(rows)} rows <44px, min={min(rows)}')
        maybe_shot(page, f'draft-room-{w}x{h}.png')
        assert errs == [], (w, errs)
        page.close()

    # 2) Saved-career screens (Season Hub, Fixtures, Playing XI)
    for w, h in [(1280, 900), (390, 844), (320, 700)]:
        page = browser.new_page(viewport={'width': w, 'height': h})
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(URL, wait_until='domcontentloaded')
        page.evaluate(
            'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
            'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',
            SAVE,
        )
        page.reload(wait_until='domcontentloaded')
        wait_for_ready_button(page, 'continue career')
        assert click(page, 'continue career'), (w, 'continue career')
        page.wait_for_function("()=>GCC8.ui.view==='season'")
        expected_adv = page.evaluate('()=>GCC8.read.xiAdvisory()')
        assert expected_adv and expected_adv.startswith('Emergency XI advisory:'), (w, expected_adv)
        assert expected_adv in page.evaluate('()=>document.body.innerText'), (w, 'hub missing verbatim xiAdvisory')

        open_menu(page)
        assert click(page, 'fixtures'), (w, 'fixtures')
        alignments = page.evaluate(
            """()=>[...document.querySelectorAll('button')]
            .filter(e=>e.checkVisibility()&&e.innerText.trim()==='Scorecard')
            .map(e=>{
              const row=e.parentElement;
              const rowStyle=getComputedStyle(row);
              const buttonRight=e.getBoundingClientRect().right;
              const rowRect=row.getBoundingClientRect();
              const rowInnerRight=rowRect.right
                -parseFloat(rowStyle.borderRightWidth)
                -parseFloat(rowStyle.paddingRight);
              return {buttonRight,rowInnerRight};
            })"""
        )
        assert len(alignments) >= 10, (w, alignments)
        misaligned = [
            item for item in alignments
            if abs(item['buttonRight'] - item['rowInnerRight']) > 1
        ]
        assert not misaligned, (w, 'Scorecard buttons miss row inner right edge', misaligned)
        assert page.evaluate('()=>document.documentElement.scrollWidth') <= w, (w, 'fixtures overflow')
        if w in (1280, 320):
            maybe_shot(page, f'fixtures-{w}x{h}.png')

        # Mid-season Playing XI: verbatim locked 10.41 xiAdvisory ONCE,
        # no literal ' +', restored Next match showing GCC8.nextCommitment()
        page.evaluate("()=>{GCC.state.round=3;GCC8.dispatch('editXI')}")
        page.wait_for_timeout(800)
        assert page.evaluate('()=>GCC8.ui.view') == 'team'
        keeper_msgs = page.evaluate(KEEPER_WALK)
        assert len(keeper_msgs) == 1, (w, 'expected 1 keeper advisory', keeper_msgs)
        assert keeper_msgs[0] == expected_adv, (w, 'XI rail advisory differs from hub xiAdvisory', keeper_msgs[0], expected_adv)

        keeper_cell = page.evaluate("""()=>{
          const sr=document.getElementById('gcc-playing-xi')?.shadowRoot;
          if(!sr)return null;
          const row=[...sr.querySelectorAll('div[role=listitem]')].find(d=>d.innerText.startsWith('KEEPER'));
          return row?row.querySelector('strong')?.textContent.trim():null;
        }""")
        assert keeper_cell is not None, (w, 'KEEPER row missing')
        assert not keeper_cell.endswith('+'), (w, 'literal + suffix on keeper row', keeper_cell)

        leaves = page.evaluate("""()=>{
          const sr=document.getElementById('gcc-playing-xi')?.shadowRoot;
          return sr?[...sr.querySelectorAll('*')].filter(e=>e.children.length===0)
            .map(e=>e.textContent.trim()).filter(Boolean):[];
        }""")
        commitment = page.evaluate('()=>GCC8.nextCommitment()')
        assert commitment, (w, 'no nextCommitment at round 3')
        assert 'Next match' in leaves, (w, 'Next match heading missing')
        assert commitment in leaves, (w, 'nextCommitment missing from Next match callout', commitment)

        # Each bowling option is capped at four overs, so four options cannot
        # cover 20 overs. Exercise the reachable four-option engine advisory.
        engine_case = page.evaluate("""()=>{
          const abbr = GCC.state.userClub.abbr;
          const originalTeam = [...GCC.state.teams[abbr]];
          const originalXI = [...GCC.state.xi];
          const players = originalTeam.map(id => GCC8.read.fitPlayer(id));
          const options = players.filter(p => ['BOWL', 'AR'].includes(p.role)).slice(0, 4);
          const batters = players.filter(p =>
            p.role === 'BAT' && Number(p.maxOvers || 0) === 0).slice(0, 7);
          const testXI = [...options, ...batters].map(p => p.id);
          if (options.length !== 4 || batters.length !== 7 ||
              new Set(testXI).size !== 11) {
            throw new Error('Could not construct the four-option test XI');
          }
          window.__visual1048OriginalXI = {abbr, originalTeam, originalXI};
          GCC.state.teams[abbr] = testXI;
          GCC.state.xi = testXI;
          const problem = GCC8.read.xiProblem();
          const advisory = GCC8.read.xiAdvisory();
          const warnings = window.GCCPlayingXI
            .buildPlayingXIViewModel().pitchRail.advisoryWarnings;
          GCC8.dispatch('editXI');
          return {problem, advisory, warnings};
        }""")
        try:
            assert engine_case['problem'] == '', (w, engine_case)
            assert 'only 4 bowling options covering 16 overs' in engine_case['advisory'], (
                w, engine_case['advisory']
            )
            assert engine_case['advisory'] in engine_case['warnings'], (
                w, engine_case
            )
        finally:
            page.evaluate("""()=>{
              const original = window.__visual1048OriginalXI;
              if (!original) return;
              GCC.state.teams[original.abbr] = original.originalTeam;
              GCC.state.xi = original.originalXI;
              delete window.__visual1048OriginalXI;
              GCC8.dispatch('editXI');
            }""")

        if w in (1280, 320):
            maybe_shot(page, f'playing-xi-{w}x{h}.png')
        assert errs == [], (w, errs)
        page.close()

    browser.close()

print('visual_1048 OK')
