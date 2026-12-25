"""Build 10.39 from 10.38: Roadmap Phase 3B secondary unification.

Stats/leaders/averages ranked + zero rows suppressed, draft board plain
round numbers, draft pool/dossier canonical tier palette (shell1039.css),
fixtures/ladder rhythm + top-four cut, archive designed empty states,
dossier sub-ratings as bars, trade rules as disclosure. No invented
statistics; frozen prior releases untouched.
"""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.38.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.39.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b, 1)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


# Shared table: opt-in rank column, row class, empty message (was dropped),
# scope=col. Existing scorecard/ladder callers unchanged unless opted in.
rep(
    'function bt({columns:e,rows:t,getRowKey:r}){return a.jsx("div",{className:cr.wrap,children:a.jsxs("table",{className:cr.table,children:[a.jsx("thead",{children:a.jsx("tr",{children:e.map(n=>a.jsx("th",{className:`${n.numeric?cr.num:""} ${n.hideNarrow?cr.hideNarrow:""}`,children:n.label},n.key))})}),a.jsx("tbody",{children:t.map((n,i)=>a.jsx("tr",{children:e.map(s=>a.jsx("td",{className:`${s.numeric?cr.num:""} ${s.hideNarrow?cr.hideNarrow:""}`,children:s.render?s.render(n):n[s.key]},s.key))},r?r(n,i):i))})]})})}',
    'function bt({columns:e,rows:t,getRowKey:r,ranked:n=!1,emptyMessage:i=null,rowClassName:o=null}){'
    'const d=n?[{key:"__rank",label:"#",numeric:!0,render:(c,u)=>u+1},...e]:e;'
    'if(!t.length&&i)return a.jsx("div",{className:"gcc1039-empty",role:"status",children:i});'
    'return a.jsx("div",{className:cr.wrap,children:a.jsxs("table",{className:cr.table,children:['
    'a.jsx("thead",{children:a.jsx("tr",{children:d.map(c=>a.jsx("th",{scope:"col",className:`${c.numeric?cr.num:""} ${c.key==="__rank"?"gcc1039-rank":""} ${c.hideNarrow?cr.hideNarrow:""}`,children:c.label},c.key))})}),'
    'a.jsx("tbody",{children:t.map((c,u)=>a.jsx("tr",{className:o?o(c,u):void 0,children:d.map(h=>a.jsx("td",{className:`${h.numeric?cr.num:""} ${h.key==="__rank"?"gcc1039-rank":""} ${h.hideNarrow?cr.hideNarrow:""}`,children:h.render?h.render(c,u):c[h.key]},h.key))},r?r(c,u):u))})]})})}',
    'shared table rank/empty/rowClass',
)

# Stats/leaders: rank only the sorted league tables (club table is squad
# order, so a # column would invent a ranking). Suppress scoreless rows:
# leaders by their primary metric (values[1] = runs/wickets; values[0] is
# matches, which kept scoreless players ranked), club rows by any recorded
# performance. Only skip values[0] when it really is matches (columns[1]
# === "M"); the season-detail table starts with "High score", and skipping
# it hid a batter whose only recorded mark was a high score of singles.
rep(
    'children:a.jsx(bt,{columns:O,rows:A.rows||[],getRowKey:(E,V)=>E.id||V})',
    'children:a.jsx(bt,{ranked:r==="leaguePlayers",columns:O,rows:(A.rows||[]).filter(E=>{const V=E.values||[],'
    'W=Array.isArray((A.columns||[])[1])?A.columns[1][0]:(A.columns||[])[1];'
    'return r==="leaguePlayers"?Number(V[1])!==0:(W==="M"?V.slice(1):V)'
    '.some(X=>X!=null&&X!=="–"&&X!=="-"&&Number(X)!==0)}),'
    'emptyMessage:"No recorded performances yet.",getRowKey:(E,V)=>E.id||V})',
    'stats ranked zero-suppressed',
)
rep(
    'render:oe=>a.jsx("button",{type:"button",className:l.inlineLinkBtn,onClick:()=>q("inspect",[oe.id]),children:a.jsx("strong",{children:oe.name})})',
    'render:oe=>a.jsxs(a.Fragment,{children:[a.jsx("button",{type:"button",className:l.inlineLinkBtn,onClick:()=>q("inspect",[oe.id]),children:a.jsx("strong",{children:oe.name})}),(oe.clubAbbr||oe.abbr||oe.club)&&a.jsx("span",{className:"gcc1039-club",children:oe.clubAbbr||oe.abbr||oe.club})]})',
    'stats club chip',
)

# Season averages: club squad order (not ranked), numeric right-align
# (align was ignored by bt), zero rows suppressed beyond the matches column.
rep(
    'children:a.jsx(bt,{columns:(c.columns||[]).map((h,p)=>({key:`c${p}`,label:Array.isArray(h)?h[0]:h,align:p===0?"left":"right"})),rows:(c.rows||[]).map(h=>({id:h.id,c0:h.name,...Object.fromEntries((h.values||[]).map((p,g)=>[`c${g+1}`,p]))}))})',
    'children:a.jsx(bt,{emptyMessage:"No season averages recorded yet.",columns:(c.columns||[]).map((h,p)=>({key:`c${p}`,label:Array.isArray(h)?h[0]:h,numeric:p>0})),'
    'rows:(c.rows||[]).filter(h=>{const p=h.values||[],g=(c.columns||[])[1];return((Array.isArray(g)?g[0]:g)==="M"?p.slice(1):p)'
    '.some(V=>V!=null&&V!=="–"&&V!=="-"&&Number(V)!==0)}).map(h=>({id:h.id,c0:h.name,...Object.fromEntries((h.values||[]).map((p,g)=>[`c${g+1}`,p]))}))})',
    'averages numeric zero-suppressed',
)

# Archive season stats table: empty message honoured (squad order, unranked).
rep(
    'rows:i.stats||[],emptyMessage:"No recorded performances."',
    'rows:i.stats||[],emptyMessage:"No recorded performances for this season yet."',
    'archive empty',
)

# Ladder: top-four cut rule on the fourth-place row itself.
rep(
    'rows:i,getRowKey:A=>A.code||A.club})}),r==="fixtures"',
    'rows:i,rowClassName:A=>A.position===4?"gcc1039-top4 gcc1039-cut":A.position<4?"gcc1039-top4":void 0,getRowKey:A=>A.code||A.club})}),r==="fixtures"',
    'ladder top-four cut',
)

# Draft board: plain round numbers, no leading zeros.
rep('children:String(u+1).padStart(2,"0")', 'children:u+1', 'draft board plain rounds')

# Dossier sub-ratings: plain list -> tier bars (Ra meter).
rep(
    'd.length>0&&a.jsx("ul",{className:l.list,children:d.map((f,w)=>a.jsxs("li",{className:l.listItem,children:[a.jsx("span",{className:l.muted,children:f.label}),a.jsx("strong",{children:f.value})]},w))})',
    'd.length>0&&a.jsx(Vr,{children:d.map((f,w)=>a.jsx(Ra,{label:f.label,value:f.value},w))})',
    'dossier sub-rating bars',
)

# Trade desk: rules wall -> collapsed disclosure, active trade above fold.
rep(
    'e.rules&&a.jsx("p",{className:l.muted,children:e.rules})',
    'e.rules&&a.jsxs("details",{className:"gcc1039-rules",children:[a.jsx("summary",{children:"Trade rules"}),a.jsx("p",{children:e.rules})]})',
    'trade rules disclosure',
)

rep('Unified 10.38 / Live + Hub Density', 'Unified 10.39 / Secondary Screens', 'build label')

marker = '</body>'
assert s.count(marker) == 1, 'body close marker'
s = s.replace(marker, '<style>' + src('src/styles/shell1039.css') + '</style>' + marker, 1)

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
