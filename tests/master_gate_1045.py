"""v10.45 master-gate smoke assertions + screenshots (320/390/1280).
Limited coverage: title, hub, stats, leaders, ladder, fixtures, Playing XI.
Draft/live/result/trade/dialog screens are not rendered here."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server,json,os,threading
ROOT=Path(__file__).resolve().parents[1];GAME=ROOT/'releases/playable/GCC-Unified-10.45.html'
SAVE=json.loads((ROOT/'tests/fixtures/sav.json').read_text(encoding='utf-8'));OUT=ROOT/'docs/master-gate-10.45';OUT.mkdir(parents=True,exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  b=GAME.read_bytes();self.send_response(200);self.send_header('Content-Type','text/html;charset=utf-8');self.end_headers();self.wfile.write(b)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start();URL=f'http://127.0.0.1:{srv.server_port}/'
def click(page,label):
 ok=page.evaluate("""n=>{const b=[...document.querySelectorAll('button')].find(x=>x.offsetParent&&x.innerText.trim().toLowerCase().startsWith(n));if(b){b.click();return true}return false}""",label);page.wait_for_timeout(650);return ok
def menu(page):
 page.evaluate("""()=>{const b=document.querySelector('[class*=_hudMenuToggle_]');const vis=[...document.querySelectorAll('button')].some(x=>x.offsetParent&&x.innerText.trim()==='STATS');if(b&&!vis)b.click()}""");page.wait_for_timeout(300)
TINY="""()=>{const out=[];const walk=r=>{for(const e of r.querySelectorAll('*')){if(e.shadowRoot)walk(e.shadowRoot);if(!e.closest('style,script')&&e.checkVisibility()&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())){const f=parseFloat(getComputedStyle(e).fontSize);if(f<(e.getRootNode()===document?11:10))out.push([e.tagName,String(e.className),f,e.textContent.trim().slice(0,24)])}}};walk(document.body);return out}"""
# 11px on shell screens; the Playing XI shadow sheet follows docs/design-system.md (10px meta/label floor).
def legible(page,w,name):
 bad=page.evaluate(TINY);assert not bad,(w,name,len(bad),bad[:5])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--no-sandbox'])
 for w,h in [(1280,900),(390,844),(320,700)]:
  page=b.new_page(viewport={'width':w,'height':h});errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
  page.goto(URL,wait_until='domcontentloaded');page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',SAVE);page.reload(wait_until='domcontentloaded')
  page.wait_for_function("()=>{const r=window.GCC8?.read;if(r?.storageReady&&!r.storageReady())return false;const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));return !!b&&!b.disabled}",timeout=15000)
  routes=page.evaluate("()=>({n:window.GCCRoutes.list().length,frozen:Object.isFrozen(window.GCC_ROUTE_REGISTRY.routes),season:window.GCCRoutes.has('season'),team:window.GCCRoutes.has('team')})")
  assert routes=={'n':15,'frozen':True,'season':True,'team':True},routes
  page.screenshot(path=str(OUT/f'title-{w}.jpg'),type='jpeg',quality=85)
  assert click(page,'continue career');page.wait_for_function("()=>GCC8.ui.view==='season'")
  for label,name in [(None,'hub'),('stats','stats'),('ladder','ladder'),('fixtures','fixtures')]:
   if label:menu(page);assert click(page,label),label
   geo=page.evaluate("()=>({sw:document.documentElement.scrollWidth,iw:innerWidth})")
   assert geo['sw']<=geo['iw'],(w,name,geo)
   legible(page,w,name)
   page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(OUT/f'{name}-{w}.jpg'),type='jpeg',quality=85)
  menu(page);assert click(page,'stats');assert click(page,'league leaders')
  legible(page,w,'leaders')
  page.screenshot(path=str(OUT/f'leaders-{w}.jpg'),type='jpeg',quality=85)
  page.evaluate("GCC8.dispatch('editXI')");page.wait_for_timeout(800)
  assert page.evaluate("()=>GCC8.ui.view")=='team'
  legible(page,w,'playing-xi')
  page.screenshot(path=str(OUT/f'playing-xi-{w}.jpg'),type='jpeg',quality=85)
  assert errs==[],(w,errs);page.close()
 b.close()
print('master_gate_1045 OK')
