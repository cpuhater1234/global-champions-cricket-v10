"""Build 10.37 from 10.36: Phase 1 quick wins."""
from pathlib import Path
import hashlib, json, re
ROOT=Path('.'); BASE=ROOT/'releases/playable/GCC-Unified-10.36.html'; OUT=ROOT/'releases/playable/GCC-Unified-10.37.html'
s=BASE.read_text(encoding='utf-8')
def rep(a,b,label=''):
    global s; assert s.count(a)==1,(label,s.count(a)); s=s.replace(a,b,1)
def src(p): return (ROOT/p).read_text(encoding='utf-8')
rep(src('src/adapters/playingXiSheet1034.js'),src('src/adapters/playingXiSheet1037.js'),'sheet1037')
m=re.search(r'window\.playingXiCSS=("(?:[^"\\]|\\.)*");',s); assert m
css=json.loads(m.group(1))+'\n'+src('src/styles/playingXi1037.css')
s=s[:m.start(1)]+json.dumps(css)+s[m.end(1):]
# REQ only chase
rep('["CRR","REQ","SR"].map','(r?.inningsNumber>=2||r?.target>0?["CRR","REQ","SR"]:["CRR","SR"]).map','REQ gate')
# stumps remap non-wicket (keep Fall of Wickets + momentInner)
rep('title:c?"Regular Season Complete":`Season ${e.year||""}`,icon:"stumps"','title:c?"Regular Season Complete":`Season ${e.year||""}`,icon:"pitch"','season pitch')
rep('a.jsx(K,{name:"stumps",size:14}),a.jsx("span",{children:"Coin Toss · Match Day"})','a.jsx(K,{name:"pitch",size:14}),a.jsx("span",{children:"Coin Toss · Match Day"})','toss pitch')
rep('a.jsx(K,{name:"stumps",size:14}),a.jsx("span",{children:t.round||"Match Day"})','a.jsx(K,{name:"pitch",size:14}),a.jsx("span",{children:t.round||"Match Day"})','round pitch')
rep('title:c.eyebrow||c.heading||"XI Balance",icon:"stumps"','title:c.eyebrow||c.heading||"XI Balance",icon:"users"','XI balance users')
rep('title:"Over by Over",icon:"stumps"','title:"Over by Over",icon:"ball"','over ball')
rep('[["how","How to play","stumps"]','[["how","How to play","clipboard"]','guides clipboard')
# safeStorageSet definition beside get
rep("function safeStorageGet(key){try{return localStorage.getItem(key)}catch(e){console.warn('GCC storage read failed',e);return null}}",
"function safeStorageGet(key){try{return localStorage.getItem(key)}catch(e){console.warn('GCC storage read failed',e);return null}}\n  function safeStorageSet(key,value){try{localStorage.setItem(key,value);return true}catch(e){console.warn('GCC storage write failed',e);return false}}",'safeStorageSet')
# Blank sprite: inline paths for g8icon names, 1.25 butt/miter
old=r"""const icon=name=>window.GCC8?.approvedIcon?.(name)||\`<svg class="g8icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><use href="#g8icon-\${name}"></use></svg>\`;"""
new=r"""const icon=name=>{const P={'arrow-down':'<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>','arrow-up':'<path d="M12 19V5"/><path d="m5 12 7-7 7 7"/>','arrows-sort':'<path d="M8 4v16"/><path d="m4 8 4-4 4 4"/><path d="M16 20V4"/><path d="m12 16 4 4 4-4"/>','building-stadium':'<path d="M4 20V10l8-5 8 5v10"/><path d="M4 20h16"/><path d="M9 20v-6h6v6"/>','calendar-event':'<rect x="4" y="5" width="16" height="15"/><path d="M4 10h16M8 3v4M16 3v4"/>','clipboard-list':'<rect x="6" y="4" width="12" height="17"/><path d="M9 4h6v3H9zM9 12h6M9 16h6"/>',cricket:'<path d="M5 21 17 5l2 2L9 21z"/><circle cx="18" cy="18" r="3"/>','cricket-ball':'<circle cx="12" cy="12" r="9"/><path d="M6 5l12 14M18 5L6 19"/>','player-track-next':'<path d="M6 5v14l10-7z"/><path d="M18 5v14"/>',search:'<circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/>','shield-check':'<path d="M12 3l8 3v6c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V6z"/><path d="m9 12 2 2 4-4"/>','shirt-sport':'<path d="M8 4 3 8l3 3v9h12v-9l3-3-5-4a4 4 0 0 1-8 0z"/>',stumps:'<path d="M6 21V6M12 21V6M18 21V6M5 4h5M14 4h5"/>',trophy:'<path d="M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3M12 14v4M8 21h8M9 18h6l1 3H8z"/>','users-group':'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2M16 6a3 3 0 0 1 0 6M18 14a5 5 0 0 1 3 4v2"/>'};return window.GCC8?.approvedIcon?.(name)||\`<svg class="g8icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linecap="butt" stroke-linejoin="miter" aria-hidden="true" focusable="false">${P[name]||P.cricket}</svg>\`};"""
rep(old,new,'blank sprite')
rep('Unified 10.36 / Sharp Icons','Unified 10.37 / Quick Wins','label')
marker='</body>'; assert s.count(marker)==1
s=s.replace(marker,'<style>'+src('src/styles/shell1037.css')+'</style>'+marker,1)
OUT.write_text(s,encoding='utf-8',newline='\n')
print('Wrote',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest())
