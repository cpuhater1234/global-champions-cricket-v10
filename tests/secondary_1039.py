"""v10.39 Phase 3B: secondary screens unification assertions + screenshots."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.39.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))
HTML = GAME.read_text(encoding='utf-8')
OUT = ROOT / 'docs/secondary-10.39'
OUT.mkdir(parents=True, exist_ok=True)

for needle in ['gcc1039-rank', 'gcc1039-top4', 'gcc1039-cut', 'gcc1039-rules',
               'gcc1039-empty', 'Trade rules', 'ranked:r==="leaguePlayers"',
               'No recorded performances yet.']:
    assert needle in HTML, needle
assert 'String(u+1).padStart(2,"0")' not in HTML, 'draft leading zeros remain'
assert 'gcc1039-top4:last-of-type' not in HTML, 'broken ladder cut selector remains'
# Club zero-filter must only skip values[0] when it is matches; the
# season-detail table starts with "High score" (PR #30 Greptile P2).
assert '(W==="M"?V.slice(1):V)' in HTML, 'high-score rows still skipped'


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        b = GAME.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html;charset=utf-8')
        self.end_headers()
        self.wfile.write(b)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'


def load(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(500)
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.wait_for_timeout(500)


def click_button(page, name):
    """Click a visible button by exact text; fail if it does not exist."""
    clicked = page.evaluate(
        """n=>{const b=[...document.querySelectorAll('button')]
          .find(x=>x.offsetParent&&x.innerText.trim().toLowerCase()===n);
          if(b)b.click();return !!b}""", name)
    assert clicked, f'button not found: {name}'
    page.wait_for_timeout(600)


def tab(page, name, heading):
    page.evaluate("""()=>{const b=document.querySelector('[class*=_hudMenuToggle_]');
      const vis=[...document.querySelectorAll('button')].some(x=>x.offsetParent&&x.innerText.trim()==='STATS');
      if(b&&!vis)b.click();}""")
    page.wait_for_timeout(300)
    click_button(page, name)
    actual = page.evaluate(
        "()=>document.querySelector('h1')?.innerText.trim()")
    assert actual == heading, (name, heading, actual)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    for w, h in [(1280, 900), (320, 700)]:
        page = b.new_page(viewport={'width': w, 'height': h})
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        load(page)
        for name, heading, shot in [('stats', 'Player stats', 'stats'),
                                    ('ladder', 'The ladder', 'ladder'),
                                    ('fixtures', 'Your fixtures', 'fixtures')]:
            tab(page, name, heading)
            if shot == 'stats':
                # Club table is squad order: no invented ranking.
                club = page.evaluate(
                    "()=>document.querySelectorAll('.gcc1039-rank').length")
                assert club == 0, (w, 'club table ranked', club)
                click_button(page, 'league leaders')
                actual = page.evaluate(
                    "()=>document.querySelector('h1')?.innerText.trim()")
                assert actual == 'League leaders', (w, actual)
                # Ranked, and no scoreless/wicketless rows ranked: primary
                # metric (3rd cell: #, player, M, Runs/Wkts) must be > 0.
                leaders = page.evaluate("""()=>[...document.querySelectorAll('table')]
                  .map(t=>[...t.querySelectorAll('tbody tr')]
                    .map(r=>[...r.cells].map(c=>c.innerText.trim())))""")
                assert leaders and all(rows for rows in leaders), (w, leaders)
                for rows in leaders:
                    for i, cells in enumerate(rows):
                        assert cells[0] == str(i + 1), (w, cells)
                        assert float(cells[3]) > 0, (w, 'scoreless ranked', cells)
            geo = page.evaluate("""()=>({sw:document.documentElement.scrollWidth,
              iw:innerWidth, ranks:document.querySelectorAll('.gcc1039-rank').length,
              top4:document.querySelectorAll('.gcc1039-top4').length,
              cut:[...document.querySelectorAll('.gcc1039-cut')].map(r=>({
                pos:r.cells[0].innerText.trim(),
                border:getComputedStyle(r.cells[0]).borderBottomWidth}))})""")
            assert geo['sw'] <= geo['iw'], (w, shot, geo)
            if shot == 'stats':
                assert geo['ranks'] > 0, (w, 'no rank column', geo)
            if shot == 'ladder':
                assert geo['top4'] == 4, (w, 'top-four cut', geo)
                assert geo['cut'] == [{'pos': '4', 'border': '2px'}], (w, geo)
            page.evaluate("()=>window.scrollTo(0,0)")
            page.screenshot(path=str(OUT / f'{shot}-{w}.jpg'), type='jpeg', quality=85)
        assert errs == [], (w, errs)
        page.close()

    # Dossier sub-rating bars + trade rules disclosure (synthetic trade window).
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    load(page)
    # Regression (PR #30 P2): a batter whose only recorded mark is a high
    # score made of singles — detail values [7,0,0,'–','–'] — must not
    # disappear from the season-detail table. Synthetic: rewrite one
    # non-bowling batter's innings to a best of 7 with no boundaries.
    mutated = page.evaluate("""()=>{const rec=GCC8.clubSeasonRecords()
        .find(({t})=>t.bowlBalls===0&&t.bestRuns>0);if(!rec)return null;
      let seen=false;
      for(const r of GCC.state.results)for(const inn of r.scorecard?.innings||[])
        for(const b of inn.batting||[])if(b.player.id===rec.p.id&&!b.dnb){
          b.runs=seen?0:7;b.fours=0;b.sixes=0;seen=true;}
      return seen?rec.p.name:null}""")
    assert mutated, 'no synthetic high-score batter prepared'
    tab(page, 'stats', 'Player stats')
    detail = page.evaluate("""name=>{const t=[...document.querySelectorAll('table')]
        .find(x=>[...x.querySelectorAll('th')].some(h=>h.innerText.trim()==='HIGH SCORE'));
      if(!t)return null;
      const row=[...t.querySelectorAll('tbody tr')]
        .find(r=>r.cells[0].innerText.includes(name));
      return row?[...row.cells].map(c=>c.innerText.trim()):null}""", mutated)
    assert detail is not None, ('high-score-only row disappeared', mutated)
    assert detail[1:] == ['7', '0', '0', '–', '–'], (mutated, detail)
    opened = page.evaluate(
        "()=>{const btn=document.querySelector('table tbody button');"
        "return btn?btn.innerText.trim():null}")
    assert opened, 'no player button in stats table'
    page.evaluate(
        "()=>document.querySelector('table tbody button').click()")
    page.wait_for_timeout(800)
    dossier = page.evaluate("""()=>({meters:document.querySelectorAll('[class*=_meter_]').length,
      core:document.body.innerText.includes('CORE RATINGS'),
      text:document.body.innerText})""")
    assert dossier['core'] and dossier['meters'] >= 3, dossier
    assert opened.split()[0] in dossier['text'], ('dossier wrong player', opened)
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)
    dispatched = page.evaluate(
        "()=>{GCC.state.year=2009;GCC.state.round=1;"
        "return GCC8.dispatch('trade',[true])}")
    assert dispatched, 'trade dispatch rejected'
    page.wait_for_timeout(800)
    trade = page.evaluate("""()=>{const d=document.querySelector('.gcc1039-rules');
      return {rules:!!d,summary:d?.querySelector('summary')?.innerText.trim(),
        open:d?.open,desk:document.body.innerText.includes('TRADE DESK'),
        selectors:document.querySelectorAll('select').length,
        actions:[...document.querySelectorAll('button')]
          .filter(b=>b.offsetParent).map(b=>b.innerText.trim())
          .filter(t=>/trade|offer|propose|swap/i.test(t))}}""")
    assert trade['desk'] and trade['rules'], trade
    assert trade['summary'] == 'TRADE RULES' and trade['open'] is False, trade
    assert trade['selectors'] >= 1 or trade['actions'], trade
    # Disclosure actually opens and carries the rules text.
    page.evaluate(
        "()=>document.querySelector('.gcc1039-rules summary').click()")
    page.wait_for_timeout(300)
    opened_rules = page.evaluate("""()=>{const d=document.querySelector('.gcc1039-rules');
      return {open:d?.open,text:d?.querySelector('p')?.innerText.trim()||''}}""")
    assert opened_rules['open'] and len(opened_rules['text']) > 50, opened_rules
    assert errs == [], errs
    page.close()

    # Draft board plain round numbers through the real new-career flow.
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate("localStorage.clear()")
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(600)
    for label in ['New career', 'Meet the franchises', 'Reveal All',
                  'Choose your club']:
        page.get_by_role('button', name=label).first.click()
        page.wait_for_timeout(400)
    assert page.evaluate("()=>GCC8.dispatch('club',[0])")
    page.wait_for_timeout(600)
    for label in ['Take Charge', 'Skip to End', 'Proceed to Draft Order',
                  'Reveal all', 'Enter the draft room']:
        page.get_by_role('button', name=label).first.click()
        page.wait_for_timeout(800)
    assert page.evaluate("()=>GCC8.ui.view") == 'draft'
    click_button(page, 'draft board')
    board = page.evaluate("""()=>{const t=document.querySelector('[class*=_draftBoardTable_]');
      if(!t)return null;
      return {rounds:[...t.rows].slice(1).map(r=>r.cells[0].innerText.trim()),
        cols:t.rows[0].cells.length,
        heading:/draft board/i.test(document.body.innerText)}}""")
    assert board and board['heading'], board
    assert board['rounds'][:3] == ['1', '2', '3'], board
    assert len(board['rounds']) >= 10 and board['cols'] > 2, board
    assert all(r == str(i + 1) for i, r in enumerate(board['rounds'])), board
    assert errs == [], errs
    page.close()

    # Archive designed empty state (synthetic completed-season history).
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    load(page)
    page.evaluate(
        "()=>{GCC.state.dynasty.history=[{year:2008,userPosition:1,wins:11,"
        "losses:3,ties:0,noResults:0,finals:true,champion:GCC.state.userClub.abbr}];"
        "return GCC8.dispatch('archive',[])}")
    page.wait_for_timeout(800)
    assert page.evaluate("()=>GCC8.ui.view") == 'archive'
    page.screenshot(path=str(OUT / 'archive-1280.jpg'), type='jpeg', quality=85)
    assert errs == [], errs
    b.close()
print('secondary_1039 OK')
