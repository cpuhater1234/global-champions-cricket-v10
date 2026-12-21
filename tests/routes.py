from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server,threading,functools,hashlib
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path!='/':self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(file.read_bytes())
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H)
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
game=Path('releases/playable/GCC-Unified-10.20.html')
def click(t):
 page.get_by_role('button',name=t).first.click(timeout=10000)
 page.wait_for_timeout(240)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM'),args=['--no-sandbox'])
 page=b.new_page()
 page.on('pageerror',lambda e:print(e))
 page.on('console',lambda m:print(m.text[:230]) if m.type=='error' else None)
 file=game;page.goto(url)
 page.set_default_timeout(8000)
 page.evaluate("x=>{for(const [k,v] of Object.entries(JSON.parse(x)))if(k!='gcc-active-tab')localStorage.setItem(k,v)}",Path('tests/fixtures/sav.json').read_text())
 page.reload();click("Continue career");page.wait_for_timeout(500)
 click("Fixtures");click("Scorecard")
 def check(label):
  print(label,page.locator('#scorebook-title').inner_text(),page.locator('#gcc104score [role=tab]').count())
  page.locator('#gcc104score [role=tab]').first.focus()
  page.keyboard.press('ArrowRight')
  assert page.locator('#innings-tab-1').get_attribute('aria-selected')=='true'
  page.keyboard.press('Escape')
  assert not page.locator('#gcc104score').count()
 check('Season')
 def ev(s):
  res=page.evaluate(s);page.wait_for_timeout(300);return res
 print(ev("()=>{let x=GCC8;x.ui.view='result';x.ui.result=GCC.state.results[0];x.render(true);return GCC.state.regularSeasonPosition}"))
 click("Full Scorecard");check('Result')
 print(ev("()=>{let x=GCC8;x.ui.view='season';x.render(true);x.dispatch('postSeason');return [x.ui.view,GCC.state.finals?.stage]}"))
 print(ev("()=>{let g=GCC;g.selectRecommendedXI();g.simulateFinals();GCC8.render(true);return g.state.finals?.stage}"))
 print(page.locator('button:visible').all_text_contents()[-14:])
 names=ev("(()=>{const v=GCCFinals.getViewModel();const m=v.bracket.find(x=>x.matchId.includes('/sf1/'));return [m.homeClubId,m.awayClubId].map(id=>v.clubsMap[id].name)})()")
 page.locator('button[data-action="OPEN_SCORECARD"][data-match-id*="/sf1/"]').first.click(timeout=10000);page.wait_for_timeout(240)
 txt=ev("document.querySelector('#gcc104score div').shadowRoot.textContent")
 assert all(n in txt for n in names),(names,txt[:200]);check('Semi')
 print(ev("()=>{GCC.advanceFinals();GCC.simulateFinals();GCC8.render(true);return GCC.state.finals.stage}"))
 print(page.locator('button:visible').all_text_contents()[-12:])
 click('Grand Final Scorecard');assert page.locator('#scorebook-title').inner_text()==ev("GCC.state.finals.gf.home.name+' vs '+GCC.state.finals.gf.away.name");check('Final')
 print(ev("()=>{GCC8.dispatch('review');GCC8.dispatch('archive');return [GCC8.ui.view,GCC.state.dynasty.history[0]?.scorecards?.length]}"))
 click("Inspect")
 print(page.locator('button:visible').all_text_contents()[-8:])
 click('2008 · Round 1 ·')
 assert page.locator('#gcc104score').get_by_text('Summary only',exact=False).count()
 check("archive")
 assert not ev("GCCScorecards.dispatch({type:'OPEN_SCORECARD',matchId:'missing'}).ok")
 page.wait_for_timeout(600)
 print(ev("GCC8_SAVE_CODEC.parse(localStorage.getItem('gcc-save-v10')).state.dynasty.history[0]?.scorecards?.length"))
 page.set_viewport_size({'width':390,'height':844})
 click('2008 · Round 2 ·')
 page.screenshot(path='.cache/mobile.png')
 print(ev("document.querySelector('#gcc104score div').shadowRoot.querySelector('[role=dialog]').getBoundingClientRect().toJSON()"))
 page.mouse.click(1,1)
 assert not page.locator('#gcc104score').count()
 page.keyboard.press('Escape')
 page.reload();click("Continue career");page.wait_for_timeout(400)
 print('restored archive',ev("GCC.state.dynasty.history[0]?.scorecards?.length"))
 assert ev("GCC.state.dynasty.history[0]?.scorecards?.length")==17
 seed=page.evaluate(Path('tests/fixtures/seed.js').read_text())
 ev("window.GCCScorecards.dispatch({type:'OPEN_SCORECARD',matchId:GCC.state.dynasty.history[0].scorecards[0].matchId})")
 page.keyboard.press('Shift+Tab')
 assert ev("document.querySelector('#gcc104score div').shadowRoot.activeElement.textContent.trim()")=='Close'
 page.keyboard.press('Escape')
 print(page.evaluate("""m=>{
 let html=()=>GCCFullScorecard.FullScorecardModal({model:m});
 if(!html().includes('Tendulkar'))throw Error('seed');
 m.innings[0].fall=null;m.innings[0].bowling[0].econ=null;m.innings[1].fall=[];m.potm=null;
 m.tieBreak={rounds:[{innings:[{club:m.innings[0].club,total:12,wickets:1,balls:6,bowler:{name:'Example'}}]}],legacy:false};
 let x=html();for(let expected of ['Wicket history unavailable','No wickets recorded','12/1','Example','—'])if(!x.includes(expected))throw Error(expected);
 if(x.includes('POTM:'))throw Error('POTM');
 for(const status of ['loading','error','empty']){m.status=status;if(!html().includes('CLOSE_SCORECARD'))throw Error(status)}
 return 'fixture states passed'
 }""",seed))
 Path('.cache/live.json').write_text(ev("JSON.stringify(GCC.state.dynasty.history[0].scorecards.map(e=>e.card))"))
