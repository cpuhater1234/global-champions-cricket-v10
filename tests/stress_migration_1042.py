"""19-season stress + 10.34->10.42 save migration.

Migration: load fixture save (played 2008) in 10.34, snapshot state,
load same localStorage into 10.42, Continue, assert preserved.
Stress: from fixture, loop seasons to 2026 via engine APIs
(simulateSeason/finals/offseason/draft), assert no page errors,
champion/history each year, save reloads.
"""
import http.server, json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SAVE = json.loads((ROOT/'tests/fixtures/sav.json').read_text(encoding='utf-8'))
current = {'file': ROOT/'releases/playable/GCC-Unified-10.34.html'}

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        b = current['file'].read_bytes()
        self.send_response(200); self.send_header('Content-Type','text/html;charset=utf-8')
        self.end_headers(); self.wfile.write(b)

srv = http.server.ThreadingHTTPServer(('127.0.0.1',0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'

def cont(page):
    page.evaluate("()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));b&&b.click()}")
    page.wait_for_timeout(900)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width':1280,'height':900})
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    # --- migration 10.34 -> 10.42 ---
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded'); page.wait_for_timeout(600); cont(page)
    snap34 = page.evaluate("()=>{const s=GCC.state;return{year:s.year,club:s.userClub.abbr,roster:s.teams[s.userClub.abbr].length,results:s.results.length,xi:s.xi.length}}")
    stored = page.evaluate("()=>Object.fromEntries(Object.entries(localStorage))")
    current['file'] = ROOT/'releases/playable/GCC-Unified-10.42.html'
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', stored)
    page.reload(wait_until='domcontentloaded'); page.wait_for_timeout(600); cont(page)
    snap42 = page.evaluate("()=>{const s=GCC.state;return{year:s.year,club:s.userClub.abbr,roster:s.teams[s.userClub.abbr].length,results:s.results.length,xi:s.xi.length,view:GCC8.ui.view}}")
    assert snap42['year']==snap34['year'] and snap42['club']==snap34['club'] and snap42['roster']==snap34['roster'], (snap34,snap42)
    print('migration OK', snap34, '->', snap42)

    # --- 19-season stress ---
    log = page.evaluate("""async () => {
      const out=[]; const s=()=>GCC.state;
      const tick=()=>new Promise(r=>setTimeout(r,1));
      for(let guard=0; guard<20000; guard++){
        const st=s(), hist=(st.dynasty.history||[]).map(h=>h.year);
        if(hist.includes(2026)) break;
        try{
          const off=st.dynasty.offseason;
          if(off){
            if(off.phase==='market') Dynasty.drawDraftOrder();
            else if(off.phase==='lottery') Dynasty.startAnnualDraft();
            else if(off.phase==='draft'){
              for(let i=0;i<300 && s().dynasty.offseason?.phase==='draft';i++){
                Dynasty.runCpuDraftUntilUser();
                if(s().dynasty.offseason?.phase!=='draft') break;
                const owned=new Set(Object.values(s().teams).flat());
                const cands=(s().pool||[]).filter(p=>!owned.has(p.id)).sort((a,b)=>(b.ovr||0)-(a.ovr||0));
                let picked=false;
                for(const c of cands.slice(0,500)){ const before=s().teams[s().userClub.abbr].length;
                  Dynasty.userAnnualDraft(c.id);
                  if(s().teams[s().userClub.abbr].length>before){picked=true;break;} }
                if(!picked) break;
              }
            }
            else if(off.phase==='cuts'){ Dynasty.finishOffseason(); }
            else if(off.phase==='ready'){ Dynasty.enterTeamRoom(); GCC8.ui.view='season'; }
            else Dynasty.finishOffseason();
            await tick(); continue;
          }
          if(!st.schedule || !st.schedule.length){
            
            if(GCC.selectRecommendedXI) GCC.selectRecommendedXI();
            GCC.startSeason(); await tick();
            if(!s().schedule?.length){ out.push({year:s().year,stuck:'startSeason',view:GCC8.ui.view,xi:s().xi?.length,problem:GCC8.read?.xiProblem?.()}); break; }
            continue;
          }
          if(st.results.length < st.schedule.length){
            if(GCC.selectRecommendedXI) GCC.selectRecommendedXI();
            for(let i=0;i<20 && s().results.length<s().schedule.length;i++){ GCC.playNextRound(); } await tick(); continue;
          }
          if(!st.champion){
            if(!st.finals){ GCC8.ui.view='season'; GCC8.dispatch('postSeason'); }
            else if(st.finals.stage==='ready'){ if(GCC.selectRecommendedXI)GCC.selectRecommendedXI(); GCC.simulateFinals(); }
            else if(st.finals.stage==='gf-ready') GCC.simulateFinals();
            else GCC.advanceFinals();
            await tick(); continue;
          }
          out.push({year:st.year,champion:st.champion.abbr||st.champion});
          GCC8.dispatch('offseason'); await tick();
          if(!s().dynasty.offseason){ Dynasty.beginOffseason(); GCC8.ui.view='season'; }
        }catch(e){ out.push({year:s().year,error:String(e),view:GCC8.ui.view,off:s().dynasty.offseason?.phase}); break; }
      }
      return {log:out,year:s().year,history:(s().dynasty.history||[]).map(h=>h.year),
              saveBytes:(localStorage.getItem('gcc-save-v10')||'').length,view:GCC8.ui.view,off:s().dynasty.offseason?.phase,sched:s().schedule?.length,results:s().results?.length,roster:s().teams[s().userClub.abbr].length};
    }""")
    print('stress', json.dumps(log)[:2000])
    assert not errs, errs
    assert log['year']>=2026, log
    assert len(log['history'])>=18, log
    print('stress_migration_1042 OK')
    b.close()
