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
game=Path('releases/playable/GCC-Unified-10.5.html' if __import__('os').environ.get('GCC105') else 'releases/playable/GCC-Unified.html')
def click(t):
 page.get_by_role('button',name=t).first.click(timeout=10000)
 page.wait_for_timeout(240)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM'),args=['--no-sandbox'])
 for n in [14,8,0]:
  file=next(Path('releases').glob('*/*('+str(n)+').html')) if n else game
  page=b.new_page()
  page.on('pageerror',lambda e:print('ERROR',e))
  page.on('console',lambda m:print(m.text[:260]) if m.type=='error' else None)
  page.goto(url)
  if n!=8:
   result=page.evaluate(Path('tests/fixtures/inn.js').read_text())
   print(n,len(result),hashlib.sha256(result.encode()).hexdigest(),flush=True)
   if n: ref=result
   else: assert ref==result
  for t in ['New career','Meet the franchises','Reveal All','Choose your club']:click(t)
  clubs=page.evaluate('GCC.state.league.map(c=>c.abbr)')
  print(n,clubs,page.evaluate('Object.keys(localStorage)'))
  file=game
  for i in range(2):
   page.reload()
   click('Continue career')
   page.wait_for_timeout(450)
   print(page.locator('body').inner_text()[:85],page.evaluate("Object.keys(localStorage)"))
   assert page.evaluate('GCC.state.league.map(c=>c.abbr)')==clubs
   assert page.evaluate("GCC8_SAVE_CODEC.parse(localStorage.getItem('gcc-save-v10')).version") ==10
   assert not page.evaluate("localStorage.getItem('gcc_dynasty_v8')")
  page.close()
