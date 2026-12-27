"""19-season stress + 10.34->10.42 save migration.

Migration: load fixture save (played 2008) in 10.34, snapshot state,
load same localStorage into 10.42, Continue, assert preserved.
Stress: from fixture, loop seasons to 2026 via engine APIs
(simulateSeason/finals/offseason/draft), assert no page errors,
champion/history each year, save reloads.
"""
import http.server, json, os, threading, time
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

WAIT_MS = 15000  # every wait is bounded; no fixed sleeps
DEADLINE_SECS = float(os.environ.get('GCC_STRESS_DEADLINE_SECS', '1200'))

def cont(page):
    page.wait_for_function(
        "()=>[...document.querySelectorAll('button')].some(x=>"
        "x.innerText.trim().toLowerCase().startsWith('continue career'))",
        timeout=WAIT_MS)
    page.evaluate("()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));if(!b)throw new Error('no Continue career button');b.click()}")
    # Career may resume on season/finals/archive/legacy views; require
    # state loaded, not a specific view (button may remain on legacy).
    page.wait_for_function(
        "()=>window.GCC?.state?.userClub?.abbr && window.GCC8?.ui?.view",
        timeout=WAIT_MS)

def snapshot(page):
    return page.evaluate(
        "()=>{const s=GCC.state;return{year:s.year,club:s.userClub.abbr,"
        "history:(s.dynasty.history||[]).map(h=>h.year),"
        "champion:(s.champion&&(s.champion.abbr||s.champion))||null,"
        "roster:s.teams[s.userClub.abbr].length}}")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width':1280,'height':900})
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    # --- migration 10.34 -> 10.42 ---
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', SAVE)
    page.reload(wait_until='domcontentloaded'); cont(page)
    snap34 = page.evaluate("()=>{const s=GCC.state;return{year:s.year,club:s.userClub.abbr,roster:s.teams[s.userClub.abbr].length,results:s.results.length,xi:s.xi.length}}")
    stored = page.evaluate("()=>Object.fromEntries(Object.entries(localStorage))")
    current['file'] = ROOT/'releases/playable/GCC-Unified-10.42.html'
    page.goto(URL, wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}', stored)
    page.reload(wait_until='domcontentloaded'); cont(page)
    snap42 = page.evaluate("()=>{const s=GCC.state;return{year:s.year,club:s.userClub.abbr,roster:s.teams[s.userClub.abbr].length,results:s.results.length,xi:s.xi.length,view:GCC8.ui.view}}")
    assert snap42['year']==snap34['year'] and snap42['club']==snap34['club'] and snap42['roster']==snap34['roster'], (snap34,snap42)
    print('migration OK', snap34, '->', snap42)

    # --- 19-season stress ---
    started = time.monotonic()
    log = page.evaluate("""async (deadlineMs) => {
      const out=[]; const s=()=>GCC.state; const deadline=Date.now()+deadlineMs; let timedOut=false;
      const tick=()=>new Promise(r=>setTimeout(r,1));
      // Auto-pick can name 5 BOWL/AR whose workload covers <20 overs;
      // repair with a feasible XI (keeper + top-workload bowlers) so a
      // seed-variable selection shortfall does not stall the stress run.
      const fixXI=()=>{
        if(GCC.selectRecommendedXI) GCC.selectRecommendedXI();
        if(!GCC8.read?.xiProblem?.()) return;
        const st=s(), byId=id=>st.pool.find(p=>p.id===id);
        const avail=(st.teams[st.userClub.abbr]||[]).map(byId).filter(Boolean)
          .filter(p=>!p.dynastyRetired && st.dynasty?.injuries?.[p.id]?.status!=='OUT');
        const wl=p=>GCC_RATINGS.bowlingWorkload(p);
        const picked=[];
        const keeper=avail.filter(p=>Number(p.keeping||0)>=65)
          .sort((a,b)=>(b.overall||0)-(a.overall||0))[0];
        if(keeper) picked.push(keeper);
        for(const p of avail.slice().sort((a,b)=>wl(b)-wl(a))){
          if(picked.filter(x=>wl(x)>0).length>=6) break;
          if(!picked.includes(p)&&wl(p)>0) picked.push(p);
        }
        for(const p of avail.slice().sort((a,b)=>(b.overall||0)-(a.overall||0))){
          if(picked.length>=11) break;
          if(!picked.includes(p)) picked.push(p);
        }
        if(picked.length===11){ st.xi=picked.map(p=>p.id); st.battingOrder=[...st.xi]; }
      };
      for(let guard=0; guard<20000; guard++){
        if(Date.now()>deadline){ timedOut=true; out.push({year:s().year,error:'stress deadline exceeded'}); break; }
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
            
            fixXI();
            GCC.startSeason(); await tick();
            if(!s().schedule?.length){ out.push({year:s().year,stuck:'startSeason',view:GCC8.ui.view,xi:s().xi?.length,problem:GCC8.read?.xiProblem?.()}); break; }
            continue;
          }
          if(st.results.length < st.schedule.length){
            fixXI();
            for(let i=0;i<20 && s().results.length<s().schedule.length;i++){ GCC.playNextRound(); } await tick(); continue;
          }
          if(!st.champion){
            if(!st.finals){ GCC8.ui.view='season'; GCC8.dispatch('postSeason'); }
            else if(st.finals.stage==='ready'){ fixXI(); GCC.simulateFinals(); }
            else if(st.finals.stage==='gf-ready') GCC.simulateFinals();
            else GCC.advanceFinals();
            await tick(); continue;
          }
          out.push({year:st.year,champion:st.champion.abbr||st.champion});
          GCC8.dispatch('offseason'); await tick();
          if(!s().dynasty.offseason){ Dynasty.beginOffseason(); GCC8.ui.view='season'; }
        }catch(e){ out.push({year:s().year,error:String(e)+' '+(e.stack||'').slice(0,800),view:GCC8.ui.view,off:s().dynasty.offseason?.phase}); break; }
      }
      return {log:out,timedOut,year:s().year,club:s().userClub.abbr,champion:(s().champion&&(s().champion.abbr||s().champion))||null,history:(s().dynasty.history||[]).map(h=>h.year),
              saveBytes:(localStorage.getItem('gcc-save-v10')||'').length,view:GCC8.ui.view,off:s().dynasty.offseason?.phase,sched:s().schedule?.length,results:s().results?.length,roster:s().teams[s().userClub.abbr].length};
    }""", DEADLINE_SECS*1000)
    elapsed = time.monotonic()-started
    print('stress', json.dumps(log)[:2000], f'elapsed={elapsed:.1f}s deadline={DEADLINE_SECS}s')
    assert elapsed <= DEADLINE_SECS, (elapsed, DEADLINE_SECS, log)
    assert not log['timedOut'], log
    bad = [e for e in log['log'] if e.get('error') or e.get('stuck')]
    assert not bad, bad
    assert not errs, errs
    # 2026 must be a completed season in history, not merely entered:
    # beginOffseason() increments year when archiving, so year>=2026
    # alone passes with only 18 completed seasons.
    assert 2026 in log['history'], log
    assert len(log['history'])>=19, log
    # Final save must reload: bounded-wait for autosave, reload, Continue,
    # compare year/club/history/champion/roster.
    # Save may be codec-encoded, so do not parse it: bounded-wait until
    # the stored value is non-empty and stable (autosave debounce done).
    page.wait_for_function(
        "()=>{const v=localStorage.getItem('gcc-save-v10')||'';"
        "if(!v)return false;"
        "if(window.__gccSaveStable!==v){window.__gccSaveStable=v;"
        "window.__gccSaveStableAt=Date.now();return false}"
        "return Date.now()-window.__gccSaveStableAt>2000}",
        timeout=WAIT_MS)
    before = snapshot(page)
    assert before['history']==log['history'] and before['club']==log['club'], (before, log)
    page.reload(wait_until='domcontentloaded'); cont(page)
    page.wait_for_function(
        "()=>(GCC.state.dynasty.history||[]).some(h=>h.year===2026)",
        timeout=WAIT_MS)
    after = snapshot(page)
    assert after==before, (before, after)
    assert not errs, errs
    print('final save reload OK', after)
    print('stress_migration_1042 OK')
    b.close()
