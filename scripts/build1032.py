"""Build GCC-Unified-10.32 from 10.31.

Rating UI tiers (Team Analysis): elite/good/fair/low at 90/80/65.
Playing XI has no tier-coloured elements; no tier colour added there.
Team Analysis badge is stumps; dossier helmet/batter glyphs removed (clean text labels).
"""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.31.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.32.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


rep(src('src/adapters/playingXiSheet1031.js'), src('src/adapters/playingXiSheet1032.js'), 'sheet source')
rep(
    'r>=90?"gold":r>=80?"green":r>=65?"paper":"muted":"muted"',
    'r>=90?"elite":r>=80?"good":r>=65?"fair":"low":"low"',
    'Va meter cutoffs',
)
rep(
    'hm={gold:ke.tierGold,green:ke.tierGreen,paper:ke.tierPaper,muted:ke.tierMuted}',
    'hm={elite:ke.tierGold,good:ke.tierGreen,fair:ke.tierPaper,low:ke.tierMuted}',
    'hm tier map',
)
rep(
    'gm={gold:ke.fillGold,green:ke.fillGreen,paper:ke.fillPaper,muted:ke.fillMuted}',
    'gm={elite:ke.fillGold,good:ke.fillGreen,fair:ke.fillPaper,low:ke.fillMuted}',
    'gm fill map',
)
rep(
    'Ny={gold:He.tierGold,green:He.tierGreen,paper:He.tierPaper,muted:He.tierMuted}',
    'Ny={elite:He.tierGold,good:He.tierGreen,fair:He.tierPaper,low:He.tierMuted}',
    'Ny player-row tier map',
)
rep(
    '{gold:"ratingTierGold",green:"ratingTierGreen",paper:"ratingTierPaper",muted:"ratingTierMuted"}[Va(e.identity.rating.value)]',
    '{elite:"ratingTierGold",good:"ratingTierGreen",fair:"ratingTierPaper",low:"ratingTierMuted"}[Va(e.identity.rating.value)]',
    'ratingTier map identity',
)
rep(
    '{gold:"ratingTierGold",green:"ratingTierGreen",paper:"ratingTierPaper",muted:"ratingTierMuted"}[Va(u.overall)]',
    '{elite:"ratingTierGold",good:"ratingTierGreen",fair:"ratingTierPaper",low:"ratingTierMuted"}[Va(u.overall)]',
    'ratingTier map overall',
)
rep('._fillGold_11k1g_59{background:var(--amber)}', '._fillGold_11k1g_59{background:var(--gcc-rating-elite)}', 'fillGold css')
rep('._fillGreen_11k1g_63{background:var(--green)}', '._fillGreen_11k1g_63{background:var(--gcc-rating-good)}', 'fillGreen css')
rep('._fillPaper_11k1g_67{background:var(--paper)}', '._fillPaper_11k1g_67{background:var(--gcc-rating-fair)}', 'fillPaper css')
rep('._fillMuted_11k1g_71{background:var(--muted)}', '._fillMuted_11k1g_71{background:var(--gcc-rating-low)}', 'fillMuted css')
rep('._tierGold_11k1g_29{color:var(--amber)}', '._tierGold_11k1g_29{color:var(--gcc-rating-elite)}', 'tierGold css')
rep('._tierGreen_11k1g_33{color:var(--green)}', '._tierGreen_11k1g_33{color:var(--gcc-rating-good)}', 'tierGreen css')
rep('._tierPaper_11k1g_37{color:var(--paper)}', '._tierPaper_11k1g_37{color:var(--gcc-rating-fair)}', 'tierPaper css')
rep('._tierMuted_11k1g_41{color:var(--muted)}', '._tierMuted_11k1g_41{color:var(--gcc-rating-low)}', 'tierMuted css')
rep('._ratingTierGold_16eew_656{color:var(--amber);font-weight:800}', '._ratingTierGold_16eew_656{color:var(--gcc-rating-elite);font-weight:800}', 'ratingTierGold css')
rep('._ratingTierGreen_16eew_661{color:var(--green);font-weight:700}', '._ratingTierGreen_16eew_661{color:var(--gcc-rating-good);font-weight:700}', 'ratingTierGreen css')
rep('._ratingTierPaper_16eew_666{color:var(--paper);font-weight:600}', '._ratingTierPaper_16eew_666{color:var(--gcc-rating-fair);font-weight:600}', 'ratingTierPaper css')
rep('._ratingTierMuted_16eew_671{color:var(--muted);font-weight:500}', '._ratingTierMuted_16eew_671{color:var(--gcc-rating-low);font-weight:500}', 'ratingTierMuted css')
rep(
    'a.jsx("strong",{className:l.ovrLarge,style:c.tone?{color:c.tone}:void 0,children:c.overall})',
    'a.jsx("strong",{className:l.ovrLarge,"data-rating-tier":(n=>{const r=Number(n);return Number.isFinite(r)?r>=90?"elite":r>=80?"good":r>=65?"fair":"low":void 0})(c.overall),children:c.overall})',
    'overall data-rating-tier',
)
rep(
    'a.jsx("p",{className:l.muted,children:"Bar colour: gold 90+ \\u00b7 green 80+ \\u00b7 pale 65+ \\u00b7 grey below 65"}),(c.primary||[]).map((u,h)=>a.jsx(Ra,{label:u.label,value:u.value},h)),(c.additional||[]).map((u,h)=>a.jsx(Ra,{label:u.label,value:u.value},`add-${h}`))',
    '((all,groups)=>{const find=lab=>all.find(x=>x.label===lab);return groups.map(([title,labels])=>{const rows=labels.map(find).filter(Boolean);return rows.length?a.jsxs("div",{className:l.metricRow,children:[a.jsxs("div",{className:"gcc-scale-head",children:[a.jsx("span",{className:l.muted,children:title}),["65","80","90"].map(t=>a.jsx("span",{className:"gcc-scale-label","data-tick":t,"aria-hidden":"true",children:t},t))]}),rows.map(u=>a.jsx(Ra,{label:u.label,value:u.value},u.label))]},title):null})})([...(c.primary||[]),...(c.additional||[])],[["Batting",["Powerplay batting","Middle overs batting","Batting at the death","Batting depth"]],["Bowling",["New ball bowling","Middle overs bowling","Death bowling","Bowling depth"]],["Fielding & Keeping",["Fielding","Wicketkeeping"]],["Balance & Roles",["Roles","As a side"]]])',
    'grouped bars and scale ticks',
)
assert s.count('case"teamAnalysis":case"ratingDetail":return{eyebrow:"SQUAD REPORT",badgeIcon:"stumps"') == 1
rep('title:"Core Ratings",icon:"helmet"','title:"Core Ratings",icon:""','remove dossier helmet')
rep('{id:"overview",label:"Skills",icon:"batter"}','{id:"overview",label:"Skills",icon:""}','remove Skills batter glyph')
rep('Unified 10.31 / Shell & Club Identity', 'Unified 10.32 / Interaction & Team Analysis', 'build label')
shell1031 = src('src/styles/shell1031.css')
shell1032 = src('src/styles/shell1032.css')
marker = '<style>' + shell1031 + '</style></body>'
assert s.count(marker) == 1
s = s.replace(marker, '<style>' + shell1031 + '</style><style>' + shell1032 + '</style></body>', 1)
OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
