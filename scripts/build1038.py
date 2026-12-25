"""Build 10.38 from 10.37: Roadmap Phase 2+3 live + hub density.

Mobile live compact (shell1038.css), desktop worm collapsed by default
with an above-the-fold sparkline of recorded over totals, Season Hub
dedupe plus manager brief / next fixtures / recent results / ladder mini
read from recorded engine state via seasonHub1038 hubBrief. No invented
statistics; frozen prior releases untouched.
"""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.37.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.38.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b, 1)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


# Versioned 1038 adapter sources.
rep(src('src/adapters/seasonHub1033.js'), src('src/adapters/seasonHub1038.js'), 'seasonHub1038')
rep(src('src/adapters/liveMatchday1033.js'), src('src/adapters/liveMatchday1038.js'), 'liveMatchday1038')

# --- Live: worm collapsed by default (was useState(!0) in matchReveal E0).
rep(
    'classic:c}=e,[u,h]=N.useState(!1),[p,g]=N.useState(!0),[y,f]=N.useState(null)',
    'classic:c}=e,[u,h]=N.useState(!1),[p,g]=N.useState(!1),[y,f]=N.useState(null)',
    'worm collapsed default',
)
# Toggle label + expanded state.
rep(
    'Me.length>=2&&a.jsx("button",{type:"button",className:l.termBtn,onClick:()=>g(S=>!S),children:p?"Hide Worm":"Run Worm"})',
    'Me.length>=2&&a.jsx("button",{type:"button",className:l.termBtn,"aria-expanded":p,onClick:()=>g(S=>!S),children:p?"Hide Worm":"Show Worm"})',
    'worm toggle label',
)
# Collapsed: sparkline strip of recorded over totals above the fold;
# expanded: the existing full Innings Progression panel, unchanged.
rep(
    'p&&Me.length>=2&&a.jsx(R,{tone:"dark",title:"Innings Progression",icon:"chartLine",children:a.jsx(A0,{rows:Me,surge:r?.surge,opening:r?.openingPowerplay||4})})',
    'Me.length>=2&&(p?a.jsx(R,{tone:"dark",title:"Innings Progression",icon:"chartLine",children:a.jsx(A0,{rows:Me,surge:r?.surge,opening:r?.openingPowerplay||4})}):'
    'a.jsxs("div",{className:"gcc1038-spark","data-worm-sparkline":"true",children:['
    'a.jsx("span",{className:"gcc1038-spark-label",children:"Run Worm"}),'
    'a.jsx("svg",{viewBox:"0 0 220 36",preserveAspectRatio:"none",role:"img","aria-label":`Run progression to ${Me.at(-1).total} for ${Me.at(-1).lost} after ${Me.at(-1).over} overs`,children:'
    'a.jsx("polyline",{fill:"none",stroke:"var(--amber)",strokeWidth:"2",points:Me.map((S,D)=>`${(D/Math.max(1,Me.length-1)*212+4).toFixed(1)},${(32-(Number(S.total)||0)/Math.max(40,...Me.map(T=>Number(T.total)||0))*28).toFixed(1)}`).join(" ")})}),'
    'a.jsx("span",{className:"gcc1038-spark-meta",children:`${Me.at(-1).total}/${Me.at(-1).lost} · Ov ${Me.at(-1).over}`})]}))',
    'worm sparkline strip',
)
# Live dedupe: "Batting first." pill duplicates the Batting / Innings to
# come side labels; chase/innings-closed context lines are kept.
rep(
    'r?.context&&a.jsx("div",{className:l.contextLine,children:r.context})',
    'r?.context&&r.context!=="Batting first."&&a.jsx("div",{className:l.contextLine,children:r.context})',
    'live context dedupe',
)

# --- Season Hub dedupe: h1 + header already say "Regular season
# complete"; the summary panel no longer repeats it as its title.
rep(
    'title:c?"Regular Season Complete":`Season ${e.year||""}`',
    'title:c?"Season Summary":`Season ${e.year||""}`',
    'hub panel title dedupe',
)

# Season Hub rail: replace the top-four-only Race panel with manager
# brief / next fixtures / recent results / ladder mini from the recorded
# state (seasonHub1038 hubBrief). Recent results exclude the latest match
# already shown in the Last Match panel above. Falls back to the previous
# Race rows if the adapter model is unavailable.
race = (
    'M.length>0&&a.jsx(at,{title:"Race for the Top Four",icon:"trophy",meta:`Rd ${s?.round||"14"} of 14`,flush:!0,'
    'children:a.jsx("ul",{className:l.list,children:M.slice(0,4).map((A,I)=>a.jsxs("li",{className:l.listItem,children:'
    '[a.jsxs("span",{children:[a.jsxs("strong",{children:[I+1,"."]})," ",A.club||A.name]}),'
    'a.jsxs("strong",{children:[A.pts??A.points??0," pts"]})]},A.code||A.club||A.name||I))})})'
)
hub_rail = (
    '(()=>{const hb=window.GCCSeasonHub?.model?.(y)?.hubBrief;'
    'if(!hb)return M.length>0?a.jsx(at,{title:"Race for the Top Four",icon:"trophy",meta:`Rd ${s?.round||"14"} of 14`,flush:!0,'
    'children:a.jsx("ul",{className:l.list,children:M.slice(0,4).map((A,I)=>a.jsxs("li",{className:l.listItem,children:'
    '[a.jsxs("span",{children:[a.jsxs("strong",{children:[I+1,"."]})," ",A.club||A.name]}),'
    'a.jsxs("strong",{children:[A.pts??A.points??0," pts"]})]},A.code||A.club||A.name||I))})}):null;'
    'const recent=(d||e.latest)?hb.lastResults.slice(1):hb.lastResults;'
    'return a.jsxs(a.Fragment,{children:['
    'hb.managerBrief.length>0&&a.jsx(at,{title:"Manager Brief",icon:"clipboard",flush:!0,defaultCollapsedOnPhone:!1,children:'
    'a.jsx("ul",{className:"gcc1038-brief",children:hb.managerBrief.map((A,I)=>a.jsxs("li",{children:'
    '[a.jsx("b",{children:A.label}),a.jsx("span",{children:A.text})]},A.label||I))})}),'
    'hb.nextFixtures.length>0&&a.jsx(at,{title:"Next Fixtures",icon:"calendar",flush:!0,defaultCollapsedOnPhone:!1,children:'
    'a.jsx("ul",{className:l.list,children:hb.nextFixtures.map(A=>a.jsxs("li",{className:l.listItem,children:'
    '[a.jsxs("span",{children:[a.jsxs("strong",{children:["Rd ",A.round]})," vs ",A.opponent.name,'
    'a.jsx("span",{className:l.muted,children:` · ${A.homeAway==="HOME"?"Home":"Away"}${A.ground?` · ${A.ground}`:""}`})]}),'
    'A.status==="next"&&a.jsx("span",{className:l.wireBadge,children:"Next"})]},A.round))})}),'
    'recent.length>0&&a.jsx(at,{title:"Recent Results",icon:"ball",flush:!0,children:'
    'a.jsx("ul",{className:l.list,children:recent.map(A=>a.jsxs("li",{className:l.listItem,children:'
    '[a.jsxs("span",{children:[a.jsxs("strong",{children:["Rd ",A.round]})," ",A.headline]}),'
    '(A.won!=null||A.noResult)&&a.jsx("span",{className:l.wireBadge,children:A.noResult?"NR":A.won?"Won":"Lost"})]},A.round))})}),'
    'hb.ladderMini.length>0&&a.jsx(at,{title:"Ladder Mini",icon:"trophy",meta:`Rd ${s?.round||"14"} of 14`,flush:!0,defaultCollapsedOnPhone:!1,children:'
    'a.jsx("ul",{className:l.list,children:hb.ladderMini.map(A=>a.jsxs("li",{className:l.listItem,children:'
    '[a.jsxs("span",{style:A.club.isUser?{color:"var(--gcc-semantic-interactive,#3ec6e0)",fontWeight:700}:void 0,children:'
    '[a.jsxs("strong",{children:[A.position,"."]})," ",A.club.name,A.club.isUser?" · You":""]}),'
    'a.jsxs("span",{className:l.muted,children:[A.won,"-",A.lost," · ",a.jsxs("strong",{children:[A.points," pts"]})]})]},A.club.abbr||A.position))})})'
    ']})})()'
)
rep(race, hub_rail, 'hub brief/next/recent/ladder-mini rail')

rep('Unified 10.37 / Quick Wins', 'Unified 10.38 / Live + Hub Density', 'build label')

marker = '</body>'
assert s.count(marker) == 1, 'body close marker'
s = s.replace(marker, '<style>' + src('src/styles/shell1038.css') + '</style>' + marker, 1)

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
