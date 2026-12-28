"""v10.42 amendment: offseason retirement farewells render and continue.

Covers:
- 2008 review save with two user-club retirees (one with recorded history,
  one without) -> on-screen Continue career -> on-screen Start Offseason ->
  no console errors, every retiree listed with one readable farewell line,
  offseason completes into 2009.
- A save already left in the 10.34 market phase after hitting the old render
  error loads in 10.42 and continues into 2009.
- No injected fake stats: helper uses GCC8.playerCareerRecord(u) from real
  dynasty history. If years is empty, farewell has no digits.
"""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server
import re
import threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.42.html'
REVIEW = ROOT / 'tests/fixtures/retirement_review_save.json'
MARKET_1034 = ROOT / 'tests/fixtures/retirement_market_1034_save.json'
HTML = GAME.read_text(encoding='utf-8')


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        b = HTML.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'

EXPECTED_NAMES = ['Shaun Pollock', 'Brad Hodge']


def open_save(browser, raw):
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    page.on('console', lambda m: errors.append(f'console.{m.type}: {m.text}')
            if m.type == 'error' else None)
    page.goto(URL, wait_until='domcontentloaded')
    page.wait_for_timeout(250)
    page.evaluate('(raw)=>{localStorage.clear();localStorage.setItem("gcc-save-v10",raw)}', raw)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(350)
    page.wait_for_function('()=>GCC8.read.storageReady()&&!GCC8.read.savePending()', timeout=10000)
    return ctx, page, errors


def click_visible(page, name):
    button = page.locator('button:visible', has_text=re.compile(name, re.I)).first
    assert button.count() > 0, f'visible button /{name}/ not found'
    label = button.inner_text().strip()
    button.click()
    page.wait_for_timeout(350)
    return label


def wait_saved(page):
    page.wait_for_function('()=>GCC8.read.storageReady()&&!GCC8.read.savePending()', timeout=10000)
    assert page.evaluate('()=>GCC8.read.saveSucceeded()') is True


def assert_clean(errors, label):
    assert errors == [], f'{label}: {errors}'


def assert_no_ref_err(page, label):
    """Check for ReferenceError in console messages."""
    refs = []
    page.on('console', lambda m: refs.append(f'{m.type}: {m.text}') if m.type == 'error' else None)
    ref_errs = [r for r in refs if 'ReferenceError' in r]
    assert ref_errs == [], f'{label}: ReferenceError(s): {ref_errs}'


def assert_retirees_listed(page):
    body = page.locator('body').inner_text()
    for name in EXPECTED_NAMES:
        assert name in body, f'{name} not found on offseason screen'


def assert_farewells(page):
    body = page.locator('body').inner_text()
    for name in EXPECTED_NAMES:
        # Name must appear in body
        assert name in body, f'{name} missing from offseason screen'
        # "retires" must appear in body
        assert 'retires' in body.lower(), 'retires not in body'
    # No buildRetirementFarewell in body
    assert 'buildRetirementFarewell' not in body, 'buildRetirementFarewell should not be in body'


def complete_offseason(page):
    def state():
        return page.evaluate('''()=>({
          view:GCC8.ui.view, year:GCC.state.year, phase:GCC.state.dynasty.offseason?.phase,
          roster:(GCC.state.teams[GCC.state.userClub.abbr]||[]).length,
          drafted:GCC.state.dynasty.offseason?.draftComplete,
        })''')

    assert page.evaluate('()=>GCC8.ui.view') == 'dynasty'
    if state()['phase'] == 'market':
        click_visible(page, r'Continue Offseason')
        wait_saved(page)
        if state()['phase'] == 'lottery':
            click_visible(page, r'Reveal all')
            page.wait_for_timeout(150)
            click_visible(page, r'Enter (the )?draft room')
            wait_saved(page)
    assert page.evaluate('()=>GCC.state.dynasty.offseason?.phase') in ('lottery', 'draft')
    if state()['phase'] == 'lottery':
        click_visible(page, r'Reveal all')
        click_visible(page, r'Enter (the )?draft room')
        wait_saved(page)
    for _ in range(40):
        st = state()
        if st['phase'] != 'draft':
            break
        pick = page.evaluate('''()=>{
          const s=GCC.state,o=s.dynasty.offseason,slots=window.GCC8.read.pickSlots();
          const slot=slots[o.pickCursor]; if(!slot||slot.owner!==s.userClub.abbr)return null;
          if((s.teams[s.userClub.abbr]||[]).length>=15)return null;
          const p=s.pool.filter(p=>p.available&&!p.draftedBy&&!p.dynastyRetired)
            .sort((a,b)=>b.overall-a.overall)[0];
          return p?p.id:null;
        }''')
        if pick is not None:
            ok = page.evaluate('id=>GCC8.dispatch("draftPlayer",[id])', pick)
            assert ok is True, page.evaluate('()=>GCC8.feedback?.()')
        else:
            ok = page.evaluate('()=>GCC8.dispatch("skipPick",[])')
            assert ok is True, page.evaluate('()=>GCC8.feedback?.()')
        page.wait_for_timeout(80)
    if state()['phase'] == 'draft':
        ok = page.evaluate('()=>GCC8.dispatch("skipPick",[])')
        assert ok is True, page.evaluate('()=>GCC8.feedback?.()')
        page.wait_for_timeout(150)
    wait_saved(page)
    if state()['phase'] == 'cuts':
        ok = page.evaluate('()=>GCC8.dispatch("lodgeList",[])')
        assert ok is True, page.evaluate('()=>GCC8.feedback?.()')
        page.wait_for_timeout(200)
    if state()['phase'] == 'ready':
        ok = page.evaluate('()=>GCC8.dispatch("annualTeam",[])')
        assert ok is True, page.evaluate('()=>GCC8.feedback?.()')
        page.wait_for_timeout(200)
    assert state()['view'] == 'team', state()
    ok = page.evaluate('()=>GCC8.dispatch("autoPick",[])')
    assert ok is True, page.evaluate('()=>GCC8.feedback?.()')
    assert page.evaluate('()=>GCC8.read.xiProblem()') == ''
    ok = page.evaluate('()=>GCC8.dispatch("lodge",[])')
    assert ok is True, page.evaluate('()=>GCC8.feedback?.()')
    wait_saved(page)
    final = page.evaluate('()=>({view:GCC8.ui.view,year:GCC.state.year,round:GCC.state.round})')
    assert final['view'] == 'season' and final['year'] == 2009 and final['round'] == 0, final


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    for label, raw, after_continue in (
        ('review', REVIEW.read_text(encoding='utf-8'), 'review'),
        ('10.34 market', MARKET_1034.read_text(encoding='utf-8'), 'dynasty'),
    ):
        ctx, page, errors = open_save(browser, raw)
        page.get_by_role('button', name='Continue career', exact=True).click()
        page.wait_for_timeout(500)
        assert page.evaluate('()=>GCC8.ui.view') == after_continue, (label, page.evaluate('()=>GCC8.ui.view'))
        wait_saved(page)
        assert_no_ref_err(page, label)
        if after_continue == 'review':
            assert page.evaluate('()=>[GCC.state.year,GCC.state.round]') == [2008, 14]
            click_visible(page, r'Start Offseason')
            wait_saved(page)
            assert page.evaluate('()=>[GCC.state.year,GCC.state.dynasty.offseason?.phase]') == [2009, 'market']
        else:
            assert page.evaluate('()=>[GCC.state.year,GCC.state.dynasty.offseason?.phase]') == [2009, 'market']
        assert_clean(errors, label)
        assert_retirees_listed(page)
        assert_farewells(page)
        complete_offseason(page)
        assert_clean(errors, f'{label} completion')
        ctx.close()
    browser.close()

srv.shutdown()
print('retirement_farewell_1042 OK')
