from playwright.sync_api import sync_playwright
from pathlib import Path
import http.server, json, threading
ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/'releases/playable/GCC-Unified-10.27.html'
SAVE=(ROOT/'tests/fixtures/sav.json').read_text()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        if self.path!='/': self.send_error(404); return
        self.send_response(200); self.send_header('Content-Type','text/html;charset=utf-8'); self.end_headers(); self.wfile.write(GAME.read_bytes())
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{srv.server_port}/'
def seed(page):
    page.goto(URL,wait_until='domcontentloaded')
    page.evaluate('v=>{localStorage.clear();for(const[k,x]of Object.entries(v))if(k!=="gcc-active-tab")localStorage.setItem(k,x)}',json.loads(SAVE))
    page.reload(wait_until='domcontentloaded')
    page.get_by_role('button',name='Continue career',exact=True).click()
    page.wait_for_function("()=>GCC8.ui.view==='season'")
def enter(page):
    page.evaluate("()=>GCC8.dispatch('editXI')"); page.wait_for_selector('#gcc-playing-xi'); page.wait_for_timeout(400)
def se(page,js):
    return page.evaluate(f"()=>{{const sh=document.getElementById('gcc-playing-xi')?.shadowRoot;return (function(sh){{{js}}})(sh);}}")
def sheet(b,w=1280,h=900,before=None):
    page=b.new_page(viewport={'width':w,'height':h}); seed(page)
    if before: page.evaluate(before)
    enter(page); return page
def lum(c):
    v=[x/255 for x in c]; v=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in v]
    return .2126*v[0]+.7152*v[1]+.0722*v[2]
def ratio(a,z): x,y=sorted([lum(a),lum(z)],reverse=True); return (x+.05)/(y+.05)
# text colour against the first opaque background behind the element
MEASURE=r"""const rgb=c=>{const n=c.match(/[\d.]+/g).map(Number);return c.startsWith('color(')?[n[0]*255,n[1]*255,n[2]*255,n[3]??1]:[n[0],n[1],n[2],n[3]??1]};
return ['[data-focus-key="confirm-xi"]','.gxi-bench-skills','.gxi-bench-row .gxi-meta','.gxi-bench-row .gxi-btn-secondary','.gxi-paper-eyebrow','.gxi-wk'].map(q=>{const e=sh.querySelector(q);let n=e,bg;while(n&&n.nodeType===1){const c=rgb(getComputedStyle(n).backgroundColor);if(c[3]>0.99){bg=c;break}n=n.parentElement||n.getRootNode().host}
return {q,fg:rgb(getComputedStyle(e).color).slice(0,3),bg:(bg||[15,28,46]).slice(0,3),size:parseFloat(getComputedStyle(e).fontSize)}})"""
def contrast(page,label):
    out={}
    for m in se(page,MEASURE):
        out[m['q']]=round(ratio(m['fg'],m['bg']),2)
        assert out[m['q']]>=4.5,(label,m,out[m['q']])
        if 'bench' in m['q']: assert m['size']>=10,(label,m)
    return out
OVERLAP="""const hits=[];for(const tr of sh.querySelectorAll('tr')){const tag=tr.querySelector('[data-form-tag="narrow"]');if(!tag)continue;const a=tag.getBoundingClientRect();if(!a.width)hits.push('hidden');
for(const btn of tr.querySelectorAll('.gxi-iconbtn')){const z=btn.getBoundingClientRect();if(a.left<z.right&&z.left<a.right&&a.top<z.bottom&&z.top<a.bottom)hits.push(tag.textContent)}}return hits"""
# Melbourne Stars is not in this save's eight-team league, so the managed club takes
# its identity and keeps the fixture squad.
STARS={'name':'Melbourne Stars','abbr':'STA','c':'#18864b','a':'#111111','t':'#ffffff'}
def as_club(abbr):
    pick="(%s)" % json.dumps(STARS) if abbr=='STA' else "s.schedule.flatMap(f=>[f.home,f.away]).find(x=>x.abbr==='%s')" % abbr
    return """()=>{const s=GCC.state,old=s.userClub.abbr,c={...s.userClub,...%s};if(c.abbr!==old){s.teams[c.abbr]=s.teams[c.abbr]||[...s.teams[old]];s.userClub=c;s.xi=s.teams[c.abbr].slice(0,11);s.battingOrder=[...s.xi]}GCC8.render(true)}""" % pick
def cta(page): return se(page,"return sh.querySelector('[data-focus-key=\\\"confirm-xi\\\"]').textContent.trim()")
def subtitle(page): return page.evaluate("()=>document.querySelector('[class*=\\\"hudMeta\\\"]').textContent")
def click_cta(page):
    se(page,"sh.querySelector('[data-focus-key=\\\"confirm-xi\\\"]').click()"); page.wait_for_timeout(900)
    return page.evaluate('()=>GCC8.ui.view')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM'),args=['--no-sandbox'])
    page=sheet(b,320,720)
    bench=se(page,"return [...sh.querySelectorAll('[data-bench-player-id]')].map(r=>({k:r.querySelector('[data-bench-skills]')?.textContent||'',o:r.scrollWidth>r.clientWidth+1}))")
    assert bench and all('BAT' in r['k'] and 'BWL' in r['k'] and not r['o'] for r in bench),bench
    assert se(page,OVERLAP)==[],se(page,OVERLAP)
    assert page.evaluate('()=>document.documentElement.scrollWidth')<=322; page.close()
    page=sheet(b)
    wk=se(page,"return [...sh.querySelectorAll('.gxi-wk')].map(t=>[t.textContent.trim(),t.getAttribute('aria-label')])")
    assert wk==[['WK','Wicketkeeper']],wk
    # Keeper choice matches the engine: highest keeping wins, batting order breaks ties.
    def keepers(first,third):
        return ("()=>{const s=GCC.state,by=new Map((s.pool||[]).map(p=>[Number(p.id),p]));"
                "const xi=(s.battingOrder||s.xi).map(id=>by.get(Number(id)));"
                "xi.forEach(p=>{p.keeping=10;if(p.role==='WK')p.role='BAT'});"
                f"xi[0].role='WK';xi[0].keeping={first};xi[2].role='WK';xi[2].keeping={third};"
                "window.__k=[xi[0].name,xi[2].name];GCC8.render(true)}")
    for first,third,want in [(70,90,1),(80,80,0)]:
        page=sheet(b,before=keepers(first,third))
        names=page.evaluate('()=>window.__k')
        badge=se(page,"return [...sh.querySelectorAll('.gxi-wk')].map(t=>t.closest('.gxi-name').textContent.trim())")
        assert len(badge)==1 and badge[0].startswith(names[want]),(first,third,names,badge)
        pill=se(page,"return [...sh.querySelectorAll('.gxi-pill')].map(t=>t.textContent.trim())")
        assert f'WK: {names[want]}' in pill,(names,pill)
        rail=se(page,"return sh.querySelector('.gxi-paper').textContent")
        assert f'{names[want]} keeps' in rail,(names,rail[:400])
        page.close()
    # Reserve names stay readable on hover and keyboard focus (paper rail).
    page=sheet(b)
    box=se(page,"const e=sh.querySelector('.gxi-paper .gxi-identity');const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}")
    page.mouse.move(box['x'],box['y']); page.wait_for_timeout(150)
    def reserve_ratio():
        m=se(page,"const e=sh.querySelector('.gxi-paper .gxi-name');const rgb=c=>c.match(/[\\d.]+/g).map(Number);"
                  "let n=e,bg;while(n&&n.nodeType===1){const c=rgb(getComputedStyle(n).backgroundColor);if(c[3]===undefined||c[3]>0.99){bg=c;break}n=n.parentElement||n.getRootNode().host}"
                  "return {fg:rgb(getComputedStyle(e).color).slice(0,3),bg:(bg||[232,226,213]).slice(0,3)}")
        return ratio(m['fg'],m['bg'])
    assert reserve_ratio()>=4.5,('hover',reserve_ratio())
    se(page,"sh.querySelector('.gxi-paper .gxi-identity').focus()"); page.wait_for_timeout(150)
    assert reserve_ratio()>=4.5,('focus',reserve_ratio())
    page.close(); page=sheet(b)
    clubs=page.evaluate("()=>[...new Set(GCC.state.schedule.flatMap(f=>[f.home.abbr,f.away.abbr]))]"); page.close()
    assert len(clubs)>=8,clubs
    clubs.append('STA')
    for abbr in clubs:
        page=sheet(b,before=as_club(abbr))
        r=contrast(page,abbr); print('contrast',abbr,r)
        want=page.evaluate('()=>GCC.state.userClub.c.toLowerCase()')
        fills=page.evaluate("()=>[...document.querySelectorAll('header svg path')].map(x=>(x.getAttribute('fill')||'').toLowerCase())")
        assert want in fills,(abbr,want,fills)
        got=se(page,"const h=c=>c.match(/\\d+/g).slice(0,3).join();return [h(getComputedStyle(sh.querySelector('.gxi-paper')).borderTopColor),h(getComputedStyle(sh.querySelector('[data-focus-key=\\\"confirm-xi\\\"]')).backgroundColor)]")
        exp=','.join(str(int(want[i:i+2],16)) for i in (1,3,5)); assert got==[exp,exp],(abbr,got,exp)
        if abbr=='STA': assert want=='#18864b'
        page.close()
    # Season states, using only the game's own actions
    page=sheet(b)  # fixture save: round 14, finals not drawn
    assert subtitle(page).endswith('Regular season complete'),subtitle(page)
    assert cta(page)=='Return to season' and click_cta(page)=='season'; page.close()
    page=b.new_page(viewport={'width':1280,'height':900}); seed(page)
    page.evaluate("()=>GCC8.dispatch('postSeason')"); page.wait_for_timeout(700)
    assert page.evaluate('()=>GCC.state.finals.stage') not in (None,'done')
    enter(page); assert subtitle(page).endswith('Finals'),subtitle(page)
    assert cta(page)=='Return to finals' and click_cta(page)=='finals'
    page.evaluate("()=>{GCC.simulateFinals();GCC.advanceFinals();GCC.simulateFinals();GCC8.render(true)}")
    assert page.evaluate('()=>GCC.state.finals.stage')=='done',page.evaluate('()=>GCC.state.finals.stage')
    assert subtitle(page).endswith('Season complete'),subtitle(page)
    # The game does not open the team sheet once the Grand Final is decided.
    page.evaluate("()=>GCC8.dispatch('editXI')"); page.wait_for_timeout(700)
    assert page.evaluate('()=>GCC8.ui.view')=='finals'; page.close()
    page=sheet(b,before="()=>{GCC.state.round=5;GCC8.render(true)}")
    assert subtitle(page).endswith('Round 6') and cta(page)=='Return to matchday',(subtitle(page),cta(page)); page.close()
    b.close(); srv.shutdown(); print('playing_xi_1027 OK')
