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
game=Path('releases/playable/GCC-Unified-10.4.html')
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
 def ev(js):return page.evaluate(js)
 def reload():
  page.reload();click("Continue career");page.wait_for_timeout(550)
 def state():return ev("[GCC8.ui.view,GCC8.ui.teamReturn,GCC.state.finals?.stage,GCC8.read.xiProblem()]")
 def injure():
  ev("""()=>{let s=GCC.state;s.dynasty.injuries[s.xi[0]]={status:'OUT',roundsLeft:2,type:'Hamstring'}}""")
 for file in [game,Path('releases/playable/GCC-10.5-XI-preview.html')]:
  reload();injure();ev("GCC8.dispatch('postSeason')");print(file,state())
  if file==game:
   page.close();page=b.new_page();page.goto(url)
   page.evaluate("x=>{for(const [k,v] of Object.entries(JSON.parse(x)))if(k!='gcc-active-tab')localStorage.setItem(k,v)}",Path('tests/fixtures/sav.json').read_text())
 assert state()[:3]==['team','finals','ready']
 def lodge(stage):
  before=ev('JSON.stringify(GCC.state.finals)')
  page.wait_for_timeout(800);reload();print('reload',state())
  assert state()[:3]==['team','finals',stage]
  assert ev('JSON.stringify(GCC.state.finals)')==before
  ev("GCC.selectRecommendedXI()");print(state())
  assert ev("GCC8.dispatch('lodge')");assert state()[0]=='finals'
  assert ev('JSON.stringify(GCC.state.finals)')==before
 lodge('ready')
 print(ev("""()=>{let s=GCC.state;let base=JSON.stringify(s.finals);for(let k=105;k<500;k++){s.finals=JSON.parse(base);s.seed=k;GCC.simulateFinals();if(s.finals.gfPair&&(s.finals.gfPair.home.abbr===s.userClub.abbr||s.finals.gfPair.away.abbr===s.userClub.abbr))break;}if(s.finals.gfPair&&s.finals.gfPair.home.abbr!==s.userClub.abbr&&s.finals.gfPair.away.abbr!==s.userClub.abbr){s.finals.gfPair.home=s.userClub;}if(!GCCFinals.dispatch({type:'ADVANCE_FINALS'}).ok)throw Error('advance');GCC8.render(true);return [s.seed,s.finals.gfPair.home.abbr,s.finals.gfPair.away.abbr,s.userClub.abbr]}"""))
 injure()
 print(ev("GCC8.dispatch('simulateFinals')"),state())
 assert state()[0]=='team';lodge('gf-ready')
 m=ev('GCCFinals.getViewModel()')
 print(m['bracket'][0],m['primaryAction'])
 assert m['stage']=='gf-ready' and m['canEditXI'] and len(m['bracket'])==3
 assert not ev("GCCFinals.dispatch({type:'PLAY_FINALS',stage:'ready'}).ok")
 assert ev("GCCFinals.dispatch({type:'OPEN_SCORECARD',matchId:GCCFinals.getViewModel().bracket[0].matchId}).ok")
 page.keyboard.press('Escape')
 Path('.cache/m105.ts').write_text("import type {FinalsViewModel} from '../contracts/FinalsViewModel';const m:FinalsViewModel="+ev('JSON.stringify(GCCFinals.getViewModel())'))
