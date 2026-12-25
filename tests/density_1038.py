"""v10.38 live + hub density: worm collapse/sparkline, mobile compact,
Season Hub dedupe + brief/next/recent/ladder-mini from recorded state."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, os, threading

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases/playable/GCC-Unified-10.38.html'
SAVE = json.loads((ROOT / 'tests/fixtures/sav.json').read_text(encoding='utf-8'))
HTML = GAME.read_text(encoding='utf-8')
OUT = ROOT / 'docs/density-10.38'
OUT.mkdir(parents=True, exist_ok=True)

assert 'data-worm-sparkline' in HTML and 'gcc1038-spark' in HTML
assert 'Manager Brief' in HTML and 'Next Fixtures' in HTML and 'Ladder Mini' in HTML
assert 'title:c?"Season Summary"' in HTML
assert 'r.context!=="Batting first."' in HTML
assert 'hubBrief' in HTML and 'wormSparkline' in HTML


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

OVERLAP_JS = """()=>{
  const els=[...document.querySelectorAll('button,span,strong,p,h1,h2,h3,td,th,li')]
    .filter(e=>e.offsetParent&&e.innerText&&e.children.length===0);
  const out=[];
  for(let i=0;i<els.length;i++)for(let j=i+1;j<els.length;j++){
    const a=els[i].getBoundingClientRect(),c=els[j].getBoundingClientRect();
    const ox=Math.min(a.right,c.right)-Math.max(a.left,c.left);
    const oy=Math.min(a.bottom,c.bottom)-Math.max(a.top,c.top);
    if(ox>4&&oy>4)out.push([els[i].innerText.slice(0,30),els[j].innerText.slice(0,30)]);
  }
  return out.slice(0,10);
}"""


def load_hub(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate(
        'v=>{localStorage.clear();for(const[k,x]of Object.entries(v))'
        'if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded')
    page.wait_for_timeout(500)
    page.get_by_role('button', name='Continue career', exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
    page.wait_for_timeout(500)


def to_live(page):
    page.evaluate("()=>GCC8.dispatch('postSeason')")
    page.wait_for_timeout(600)
    page.locator('[data-finals-action]').first.click()
    page.wait_for_timeout(500)
    if page.evaluate("()=>GCC8.ui.modal") == 'tossChoice':
        page.evaluate("()=>GCC8.dispatch('tossBat')")
        page.wait_for_timeout(500)
    page.get_by_role('button', name='Start Match').first.click()
    page.wait_for_timeout(400)
    page.evaluate("""()=>{
      const b=[...document.querySelectorAll('button')]
        .find(x=>x.offsetParent&&x.innerText.trim()==='8×');
      if(b)b.click();
    }""")
    page.wait_for_selector('[data-worm-sparkline]', timeout=30000)
    page.evaluate("""()=>{
      const b=[...document.querySelectorAll('button')]
        .find(x=>x.offsetParent&&x.innerText.trim()==='Pause');
      if(b)b.click();
      window.scrollTo(0,0);
    }""")
    page.wait_for_timeout(400)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    for w, h in [(1280, 900), (390, 844), (320, 700)]:
        page = b.new_page(viewport={'width': w, 'height': h})
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        load_hub(page)
        text = page.evaluate("()=>document.body.innerText")
        needles = ['SEASON SUMMARY', 'MANAGER BRIEF', 'Playing XI ready', 'LADDER MINI']
        if w == 1280:  # Last/Recent rail panels stay collapsed on phone
            needles += ['RECENT RESULTS', 'Sydney Sixers won by']
        for needle in needles:
            assert needle in text, (w, needle)
        assert 'REGULAR SEASON COMPLETE' not in text, (w, 'panel title duplicate')
        geo = page.evaluate("""()=>({
          sw:document.documentElement.scrollWidth, iw:innerWidth,
          cards:[...document.querySelectorAll('[class*=_metricCard_]')]
            .filter(e=>e.offsetParent).map(e=>Math.round(e.getBoundingClientRect().top)),
        })""")
        assert geo['sw'] <= geo['iw'], (w, geo)
        if w <= 390:
            assert len(set(geo['cards'])) == 1, (w, 'metric strip not one row', geo)
        assert page.evaluate(OVERLAP_JS) == [], (w, 'hub overlap')
        page.evaluate("()=>window.scrollTo(0,0)")
        page.screenshot(path=str(OUT / f'hub-{w}.jpg'), type='jpeg', quality=85)

        if w == 1280:
            # Synthetic mid-season model: next fixtures, user outside top
            # four in ladder mini, brief gap, recorded winner composition.
            model = page.evaluate("""()=>{
              const clubs=['SIX','MI','STR','SCO','WAR','GT'].map(a=>({abbr:a,name:a+' Club',ground:a+' Oval'}));
              const schedule=Array.from({length:6},(_,i)=>({round:i+1,home:clubs[0],away:clubs[(i%5)+1],ground:'SCG'}));
              const results=[{round:1,winner:{abbr:'SIX'},marginText:'by 10 runs',scorecard:{}},{round:2,status:'noResult',abandoned:true}];
              const table={}; clubs.forEach((c,i)=>{table[c.abbr]={club:c,p:2,w:2-i>0?1:0,l:1,pts:[2,8,6,6,4,4][i],nrr:0.1*i}});
              const state={year:2008,userClub:clubs[0],league:clubs,schedule,results,table,
                teams:{SIX:[1]},pool:[{id:1,name:'P1',role:'BAT',ovr:80}],xi:[1,2,3,4,5,6,7,8,9,10,11],
                dynasty:{injuries:{}},round:2};
              const m=GCCSeasonHub.model(state);
              const live=GCCLiveMatchday.model({userClub:clubs[0],league:clubs,
                liveMatch:{battingTeam:clubs[0],bowlingTeam:clubs[1],runs:40,wickets:1,balls:30,
                  runWorm:[{over:1,firstInningsRuns:8},{over:5,firstInningsRuns:40}]}});
              const tradeState={...state,year:2009,round:1,
                dynasty:{injuries:{},tradeDealsByYear:{2009:{SIX:1}}}};
              const tradeModel=GCCSeasonHub.model(tradeState);
              const calls=[];
              const tradeOk=GCCSeasonHub.dispatch({type:'OPEN_TRADE_DESK'},
                {state:tradeState,GCC8:{dispatch:(n,a)=>{calls.push([n,a]);return true;},render(){}}});
              const tradeRejected=GCCSeasonHub.dispatch({type:'OPEN_TRADE_DESK'},
                {state:tradeState,GCC8:{dispatch:()=>false,render(){}}});
              const spent=GCCSeasonHub.model({...tradeState,
                dynasty:{injuries:{},tradeDealsByYear:{2009:{SIX:2}}}});
              return {hb:m.hubBrief,last:m.lastResult,fx:m.fixtures,trades:m.tradesRemaining,
                spark:live.wormSparkline,
                trade:{remaining:tradeModel.tradesRemaining,canOpen:tradeModel.canOpenTrades,
                  ok:tradeOk,calls,rejected:tradeRejected,
                  spentRemaining:spent.tradesRemaining,spentCanOpen:spent.canOpenTrades,
                  liveRemaining:GCCSeasonHub.model(GCC.state).tradesRemaining,
                  liveAllowance:GCC8.read.tradeAllowance()}};
            }""")
            hb = model['hb']
            assert [f['round'] for f in hb['nextFixtures']] == [3, 4, 5], hb
            assert hb['ladderMini'][-1]['club']['abbr'] == 'SIX', hb['ladderMini']
            assert hb['ladderMini'][-1]['position'] == 6, hb['ladderMini']
            assert any('behind 4th' in line['text'] for line in hb['managerBrief']), hb
            assert model['fx'][1]['abandoned'] and model['fx'][1]['noResult'], model['fx'][1]
            assert 'Abandoned' in model['fx'][1]['resultText'], model['fx'][1]
            assert model['hb']['lastResults'][0]['abandoned'], model['hb']['lastResults']
            assert any(l['label'] == 'Trades' for l in hb['managerBrief']), hb
            assert model['last']['headline'] != 'Completed', model['last']
            assert model['spark']['lastTotal'] == 40 and model['spark']['wormDefaultCollapsed'], model
            trade = model['trade']
            assert trade['remaining'] == 1 and trade['canOpen'], trade
            assert trade['ok'] == {'ok': True} and trade['calls'] == [['trade', [True]]], trade
            assert trade['rejected']['ok'] is False, trade
            assert trade['spentRemaining'] == 0 and not trade['spentCanOpen'], trade
            assert trade['liveRemaining'] == trade['liveAllowance'], trade

        to_live(page)
        text = page.evaluate("()=>document.body.innerText")
        assert 'RUN WORM' in text and 'Show Worm' in text, (w, 'sparkline/toggle')
        assert 'INNINGS PROGRESSION' not in text, (w, 'worm not collapsed')
        assert 'Batting first.' not in text, (w, 'context duplicate')
        geo = page.evaluate("""()=>{
          const spark=document.querySelector('[data-worm-sparkline]').getBoundingClientRect();
          const controls=[...document.querySelectorAll('section')]
            .find(e=>e.innerText&&e.innerText.includes('BROADCAST CONTROLS'));
          return {sw:document.documentElement.scrollWidth,iw:innerWidth,
                  sparkBottom:Math.round(spark.bottom+scrollY),
                  controlsTop:controls?Math.round(controls.getBoundingClientRect().top+scrollY):null};
        }""")
        assert geo['sw'] <= geo['iw'], (w, geo)
        if w == 1280:
            assert geo['sparkBottom'] < 900 and geo['controlsTop'] < 900, geo
        assert page.evaluate(OVERLAP_JS) == [], (w, 'live overlap')
        page.evaluate("()=>window.scrollTo(0,0)")
        page.screenshot(path=str(OUT / f'live-{w}.jpg'), type='jpeg', quality=85)
        if w == 1280:
            page.evaluate("""()=>{
              const b=[...document.querySelectorAll('button')]
                .find(x=>x.offsetParent&&x.innerText.trim()==='Show Worm');
              b.click();
            }""")
            page.wait_for_timeout(400)
            assert 'INNINGS PROGRESSION' in page.evaluate("()=>document.body.innerText")
            page.evaluate("""()=>{
              const b=[...document.querySelectorAll('button')]
                .find(x=>x.offsetParent&&x.innerText.trim()==='Hide Worm');
              b.click();
            }""")
            page.wait_for_timeout(300)
            assert page.locator('[data-worm-sparkline]').count() == 1
        assert not errs, (w, errs)
        page.close()
    b.close()
srv.shutdown()
print('density_1038 OK')
