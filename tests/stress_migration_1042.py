"""19-season stress + 10.34->10.42 save migration.

Migration: load fixture save (played 2008) in 10.34, snapshot state,
load same localStorage into 10.42, Continue, assert preserved.
Stress: from fixture, loop seasons to 2026 via engine APIs
(simulateSeason/finals/offseason/draft), assert no page errors,
champion/history each year, save reloads.
"""
import http.server, json, os, subprocess, sys, threading, time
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
# Watchdog (PR #41 Greptile P2): the in-page deadline cannot fire if the
# browser freezes inside evaluate(), so a parent process ends the worker
# after the stress deadline plus a migration/reload grace period.
if os.environ.get('GCC_STRESS_CHILD') != '1':
    env = dict(os.environ, GCC_STRESS_CHILD='1')
    try:
        r = subprocess.run([sys.executable, '-u', __file__], env=env,
                           timeout=DEADLINE_SECS + 300)
    except subprocess.TimeoutExpired:
        print(f'stress watchdog: worker exceeded {DEADLINE_SECS + 300:.0f}s, killed')
        sys.exit(1)
    sys.exit(r.returncode)

def cont(page):
    # PR #41 Greptile P2: both builds reject commands while the
    # saved-progress (storage) check runs, so wait for storageReady and
    # an enabled Continue button, and retry the click (bounded) until
    # the career state actually loads.
    page.wait_for_function(
        "()=>{const r=window.GCC8?.read;"
        "if(r?.storageReady && !r.storageReady())return false;"
        "const b=[...document.querySelectorAll('button')].find(x=>"
        "x.innerText.trim().toLowerCase().startsWith('continue career'));"
        "return !!b && !b.disabled && b.getAttribute('aria-disabled')!=='true'}",
        timeout=WAIT_MS)
    deadline = time.monotonic() + WAIT_MS/1000
    while True:
        page.evaluate("()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim().toLowerCase().startsWith('continue career'));if(b&&!b.disabled)b.click()}")
        try:
            # Career may resume on season/finals/archive/legacy views;
            # require state loaded, not a specific view.
            page.wait_for_function(
                "()=>window.GCC?.state?.userClub?.abbr && window.GCC8?.ui?.view",
                timeout=2000)
            return
        except Exception:
            if time.monotonic() >= deadline:
                raise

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
    # Bounded evaluate (PR #41 Greptile P2): each evaluate runs at most
    # CHUNK_ITERS guard iterations / CHUNK_MS, then returns to Python,
    # which enforces the wall-clock deadline and a total chunk cap
    # between chunks. A frozen chunk is caught by the watchdog parent.
    CHUNK_ITERS, CHUNK_MS, MAX_CHUNKS = 250, 10000, 200
    stress_js = """async ([maxIters, chunkMs, deadlineMs]) => {
      const out=[]; const s=()=>GCC.state; const deadline=Date.now()+deadlineMs;
      const chunkEnd=Date.now()+chunkMs; let timedOut=false, done=false, iters=0;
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
      for(let guard=0; guard<maxIters; guard++, iters++){
        if(Date.now()>deadline){ timedOut=true; done=true; out.push({year:s().year,error:'stress deadline exceeded'}); break; }
        if(Date.now()>chunkEnd) break;
        const st=s(), hist=(st.dynasty.history||[]).map(h=>h.year);
        if(hist.includes(2026)){ done=true; break; }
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
            if(!s().schedule?.length){ done=true; out.push({year:s().year,stuck:'startSeason',view:GCC8.ui.view,xi:s().xi?.length,problem:GCC8.read?.xiProblem?.()}); break; }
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
        }catch(e){ done=true; out.push({year:s().year,error:String(e)+' '+(e.stack||'').slice(0,800),view:GCC8.ui.view,off:s().dynasty.offseason?.phase}); break; }
      }
      if((s().dynasty.history||[]).some(h=>h.year===2026)) done=true;
      return {log:out,timedOut,done,iters,year:s().year,club:s().userClub.abbr,champion:(s().champion&&(s().champion.abbr||s().champion))||null,history:(s().dynasty.history||[]).map(h=>h.year),
              saveBytes:(localStorage.getItem('gcc-save-v10')||'').length,view:GCC8.ui.view,off:s().dynasty.offseason?.phase,sched:s().schedule?.length,results:s().results?.length,roster:s().teams[s().userClub.abbr].length};
    }"""
    log = None; all_log = []; total_iters = 0
    for chunk in range(MAX_CHUNKS):
        remaining_ms = (DEADLINE_SECS - (time.monotonic()-started)) * 1000
        assert remaining_ms > 0, ('stress deadline exceeded between chunks', chunk, all_log[-3:])
        log = page.evaluate(stress_js, [CHUNK_ITERS, CHUNK_MS, remaining_ms])
        all_log.extend(log['log']); total_iters += log['iters']
        print(f"stress chunk {chunk+1} iters={total_iters} year={log['year']} "
              f"history={len(log['history'])} done={log['done']}", flush=True)
        if log['done']:
            break
    else:
        raise AssertionError(f'stress exceeded {MAX_CHUNKS} bounded chunks '
                             f'({total_iters} iterations) without finishing')
    log['log'] = all_log
    print(f'stress chunks={chunk+1} iterations={total_iters}')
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
    # PR #41 Greptile P2: an unchanged stored value does not prove the
    # final autosave finished (checkpoint transaction precedes the
    # localStorage write). Require savePending false + saveSucceeded
    # true, then the stored value stable, before reloading.
    page.wait_for_function(
        "()=>{const r=window.GCC8?.read;"
        "if(r?.savePending && r.savePending())return false;"
        "if(r?.saveSucceeded && !r.saveSucceeded())return false;"
        "const v=localStorage.getItem('gcc-save-v10')||'';"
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
