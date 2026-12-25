"""Build GCC-Unified-10.35 from 10.34: v1.0 detail defects (D1-D8, D16, wk +)."""
from pathlib import Path
import hashlib, json, re

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.34.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.35.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b, 1)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


# D1: Club confirm dialog — join meta array [city, region, league] with " · "
rep(
    'a.jsxs("p",{className:l.muted,children:[e.meta,e.ground?` · ${e.ground}`:""]})',
    'a.jsxs("p",{className:l.muted,children:[Array.isArray(e.meta)?e.meta.filter(Boolean).join(" · "):e.meta,e.ground?` · ${e.ground}`:""]})',
    'D1 clubConfirm meta join',
)

# D5: Season hub Ground & conditions — deduplicate trait/weather label (e.g. "Normal conditions")
rep(
    'W=A.format?"14 rounds · Top 4 finals":[V,E,O].filter(Boolean).join(" · ")||A.pitch?.description||"Conditions confirmed on matchday"',
    'W=A.format?"14 rounds · Top 4 finals":[V,E&&(!V||V.trim().toLowerCase()!==E.trim().toLowerCase())?E:"",O].filter(Boolean).join(" · ")||A.pitch?.description||"Conditions confirmed on matchday"',
    'D5 dedupe weather/trait',
)

# D6: Club confirm dialog — demote "Back to Clubs" to ghost so only "Take Charge" is prominent
rep(
    'case"clubConfirm":return a.jsxs(a.Fragment,{children:[a.jsx(Y,{variant:"secondary",onClick:()=>t(),children:"Back to Clubs"}),a.jsx(Y,{variant:"primary",arrow:"→",onClick:()=>r("confirmClub",[]),children:"Take Charge"})]});',
    'case"clubConfirm":return a.jsxs(a.Fragment,{children:[a.jsx(Y,{variant:"ghost",onClick:()=>t(),children:"Back to Clubs"}),a.jsx(Y,{variant:"primary",arrow:"→",onClick:()=>r("confirmClub",[]),children:"Take Charge"})]});',
    'D6 clubConfirm Back to Clubs ghost',
)

# D7: Result worm chart — differentiate lines by stroke style (solid vs dashed) as well as hue
rep(
    'return a.jsxs("g",{children:[a.jsx("polyline",{fill:"none",stroke:m,strokeWidth:"2",points:b}),w.points.filter(v=>v.wicket)',
    'return a.jsxs("g",{children:[a.jsx("polyline",{fill:"none",stroke:m,strokeWidth:"2",strokeDasharray:k===1?"6 3":void 0,"data-series-style":k===1?"dashed":"solid",points:b}),w.points.filter(v=>v.wicket)',
    'D7 worm polyline dash style',
)
rep(
    'a.jsx(Q,{children:t.map((w,k)=>a.jsxs("span",{className:l.muted,children:[a.jsx("strong",{style:{color:w.colour||(k===0?"var(--amber)":"var(--pitch-2)")},children:"●"})," ",w.name]},w.name||k))})',
    'a.jsx(Q,{children:t.map((w,k)=>{const m=w.colour||(k===0?"var(--amber)":"var(--pitch-2)");return a.jsxs("span",{className:l.muted,style:{display:"inline-flex",alignItems:"center",gap:"6px"},children:[a.jsx("svg",{width:"20",height:"8",viewBox:"0 0 20 8","aria-hidden":"true",children:a.jsx("line",{x1:"0",y1:"4",x2:"20",y2:"4",stroke:m,strokeWidth:"2",strokeDasharray:k===1?"5 3":void 0})}),w.name]},w.name||k)})})',
    'D7 worm legend line swatch',
)

# D8: Append playingXi1035.css into Shadow DOM CSS bundle (leaving 10.34 CSS untouched)
m = re.search(r'window\.playingXiCSS=("(?:[^"\\]|\\.)*");', s)
assert m, 'playingXiCSS anchor'
css = json.loads(m.group(1)) + '\n' + src('src/styles/playingXi1035.css')
s = s[:m.start(1)] + json.dumps(css) + s[m.end(1):]


# D16: Offseason voluntary release — expose Manage squad toggle, keep overview,
# and supply canRelease matching bind('release') guards.
rep(
    """ X.managementRows=()=>{
  const m=X.offseasonState(),tradeIcon=X.designIcon('users-group');
  return X.filterSquad(m.players).map(p=>({
   id:p.id,name:p.name,role:p.role,roleLabel:X.roleLine(p),overall:p.overall,
   status:X.managementTagData(p),releaseDisabled:!m.remaining||!!p.dynastyReplacement,tradeIcon,
  }));
 };""",
    """ X.managementRows=()=>{
  const m=X.offseasonState(),tradeIcon=X.designIcon('users-group'),canIds=new Set(read.contractCandidates());
  return X.filterSquad(m.players).map(p=>({
   id:p.id,name:p.name,role:p.role,roleLabel:X.roleLine(p),overall:p.overall,
   status:X.managementTagData(p),releaseDisabled:!m.remaining||!!p.dynastyReplacement||!canIds.has(p.id),
   canRelease:m.remaining>0&&!p.dynastyReplacement&&canIds.has(p.id),tradeIcon,
  }));
 };""",
    'D16 managementRows canRelease',
)

rep(
    """  if(managing)return {heading,managing,scouting,players:players.length,remaining,allowance:X.departureData(),
   filters:X.ui.squadFilter||'ALL',managed:X.managementRows(),
   continueAction:vacancies?'reviewList':'keepSquad',continueLabel:vacancies?'Continue to draft draw':'Keep squad · review XI',
   rules:'management',
  };""",
    """  const overview={club:s.userClub.name,year:s.year,vacancies,staying:players.length,retired:retired.map(p=>p.name),need:m.need,issues:X.managementSummaryData()};
  if(managing)return {heading,managing,scouting,overview,players:players.length,remaining,allowance:X.departureData(),
   filters:X.ui.squadFilter||'ALL',managed:X.managementRows(),
   continueAction:vacancies?'reviewList':'keepSquad',continueLabel:vacancies?'Continue to draft draw':'Keep squad · review XI',
   rules:'management',
  };""",
    'D16 keep overview when managing',
)

rep(
    'a.jsx(Y,{variant:"secondary",onClick:()=>q("trade",[]),children:"Propose Trade"})]})})',
    'a.jsx(Y,{variant:"secondary",onClick:()=>q("offseasonPane",[t.managing?"overview":"players"]),children:t.managing?"Back to Overview":"Manage squad"}),a.jsx(Y,{variant:"secondary",onClick:()=>q("trade",[]),children:"Propose Trade"})]})})',
    'D16 Manage squad toggle button',
)

# Wicketkeeper scorecard notation: use literal + instead of dagger †
rep(
    "var suffix = (isCaptain ? ' (c)' : '') + (isKeeper ? ' †' : '') + (isNotOut ? ' *' : '');",
    "var suffix = (isCaptain ? ' (c)' : '') + (isKeeper ? ' +' : '') + (isNotOut ? ' *' : '');",
    'wicketkeeper scorecard + suffix',
)

# Build label
s = re.sub(r'Unified 10\.3[45] / [^\'"]+', 'Unified 10.35 / Detail Defects', s, count=1)

# Append shell1035.css right after shell1034.css
shell1035 = src('src/styles/shell1035.css')
marker = '</body>'
assert s.count(marker) == 1, 'body close marker'
s = s.replace(marker, '<style>' + shell1035 + '</style></body>', 1)

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
