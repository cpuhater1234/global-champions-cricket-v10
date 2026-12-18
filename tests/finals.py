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
 errors=[];page.on('pageerror',lambda e:errors.append(e))
 page.on('console',lambda m:print(m.text[:230]) if m.type=='error' else None)
 file=game;page.goto(url)
 page.set_default_timeout(8000)
 page.evaluate("x=>{for(const [k,v] of Object.entries(JSON.parse(x)))if(k!='gcc-active-tab')localStorage.setItem(k,v)}",Path('tests/fixtures/sav.json').read_text())
 def ev(js):return page.evaluate(js)
 def reload():
  page.reload();click("Continue career");page.wait_for_timeout(550)
 def state():return ev("[GCC8.ui.view,GCC8.ui.teamReturn,GCC.state.finals?.stage,GCC8.read.xiProblem()]")
 file=Path('releases/playable/GCC-Unified-10.5.html')
 def start(outside=False):
  page.evaluate("x=>{localStorage.clear();for(const [k,v] of Object.entries(JSON.parse(x)))if(k!='gcc-active-tab')localStorage.setItem(k,v)}",Path('tests/fixtures/sav.json').read_text())
  reload()
  if outside:ev('GCC.state.table[GCC.state.userClub.abbr].pts=0;GCC.state.regularSeasonPosition=8')
  assert ev("GCC8.dispatch('postSeason')")
  page.wait_for_timeout(500)
 def cover(stage):
  original=ev("""()=>{const s=GCC.state, roster=s.teams[s.userClub.abbr];
   const out=roster.filter(i=>GCC.byId(i).role==='BAT').concat(roster.filter(i=>!['BAT','WK-BAT'].includes(GCC.byId(i).role))).slice(0,roster.length-10);
   for(const i of out)s.dynasty.injuries[i]={type:'Hamstring',roundsLeft:2,status:'OUT'};
   GCC8.render(true);return out.find(i=>GCC8.read.coverStatus(i).canSign&&GCC8.read.replacements(i).length)}""")
  print('injured',original,state())
  assert original
  click('Edit Playing XI')
  before=ev('JSON.stringify(GCC.state.finals)')
  for accept in [False,True]:
   assert ev(f"GCC8.dispatch('cover',[{original}])")
   page.wait_for_timeout(300)
   candidate=ev(f'GCC8.read.replacements({original})[0]')
   click("Sign Cover" if accept else "Cancel")
   page.wait_for_timeout(950);reload()
   print('cover',accept,state())
   assert state()[:3]==['team','finals',stage]
   assert ev(f'GCC.state.dynasty.replacementFor[{original}]')==(candidate if accept else None)
   assert ev('JSON.stringify(GCC.state.finals)')==before
  ev('GCC.selectRecommendedXI()')
  print(state())
  assert ev("GCC8.dispatch('lodge')")
  assert state()[0]=='finals' and ev('JSON.stringify(GCC.state.finals)')==before
 def check(stage):
  page.locator('#gcc-finals').wait_for()
  m=ev('GCCFinals.getViewModel()')
  print(stage,m['userOutcome'],[(r['homeSeed'],r['awaySeed'],r['marginText']) for r in m['bracket']])
  assert stage==m['stage']
  for width in [375,1366]:
   page.set_viewport_size(dict(width=width,height=800));page.wait_for_timeout(220)
   scroll,client,body,*targets=ev("""()=>{let host=document.querySelector('#gcc-finals');return [host.scrollWidth,host.clientWidth,document.body.scrollWidth,...[...host.shadowRoot.querySelectorAll('button')].map(b=>b.offsetHeight)]}""")
   assert scroll<=client and body<=width and min(targets)>=44
   if width==375:page.screenshot(path='.cache/'+stage+'.png',full_page=True)
  return m
 def play():
  page.locator('[data-finals-action]').click();page.wait_for_timeout(400)
  if ev('GCC8.ui.modal')=='tossChoice':assert ev("GCC8.dispatch('tossBat')")
  print(state(),ev('GCC8.ui.modal'))
  assert ev("GCC8.dispatch('matchSkip')")
  page.wait_for_timeout(400)
 start()
 assert check('ready')['userOutcome']=='active'
 for status in ['loading','empty','error']:
  html=page.evaluate("status=>GCCFinalsBracket.FinalsBracketScreen({model:{status,errorMessage:status==='error'?'Failed to load':null}})",status)
  assert '<button' not in html and 'engine' not in html
  if status=='error':assert 'Failed to load' in html
 ev('GCC.state.seed=105')
 play()
 check('semis')
 click('Advance to Grand Final')
 check('gf-ready')
 play()
 m=check('done')
 assert m['userOutcome']=='eliminated_sf'
 for i,r in enumerate(m['bracket']):
  assert r['scorecardAvailable']
  page.locator('article [data-action=OPEN_SCORECARD]').nth(i).click()
  assert page.locator('#scorebook-title').inner_text()==' vs '.join(m['clubsMap'][r[k]]['name'] for k in ['homeClubId','awayClubId'])
  page.keyboard.press('Escape')
 click('Season Review')
 assert state()[0]=='review'
 for seed,outcome in [(2,'champion'),(4,'runner_up')]:
  start()
  ev(f'GCC.state.seed={seed};GCC.simulateFinals();GCC.advanceFinals();GCC.simulateFinals();GCC8.render(true)')
  assert check('done')['userOutcome']==outcome
 start(True)
 assert check('done')['userOutcome']=='non_qualifier'
 start()
 cover('ready')
 start()
 ev('GCC.state.seed=2;GCC.simulateFinals();GCC.advanceFinals();GCC8.render(true)')
 assert check('gf-ready')['canEditXI']
 cover('gf-ready')
 assert not errors,errors
 print('Finals release checks passed')
