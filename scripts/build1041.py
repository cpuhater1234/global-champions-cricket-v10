"""Build 10.41 from 10.40: earlier merged remainders.

- PR #28: Content-Security-Policy meta on the single-file playable.
  Inline script/style are the game itself, so 'unsafe-inline' is
  required; everything else is locked down (no network, no framing
  sources, data:/blob: images and fonts only).
- PR #29: engine seasonTradeCap honours a recorded custom trade
  allowance cap from legacy save shapes instead of assuming two;
  GCC8.read.tradeAllowance() is the single live read (recorded cap +
  transaction-ledger fallback in seasonTradeCounts). Adapter does not
  recompute the allowance on the live state.
- Frozen drift: playerDossier1041 canonical 90/80/65 tiers
  (Elite/Good/Fair/Low); legacy tier labels recomputed.
- PR #25 audit: ratingTier fallback already canonical 90/80/65
  (playingXiSheet1037); see docs/remainders-10.41/README.md.
Frozen prior releases untouched.
"""
from pathlib import Path
import hashlib, json, re

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.40.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.41.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b, 1)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


rep(src('src/adapters/seasonHub1038.js'), src('src/adapters/seasonHub1041.js'),
    'seasonHub1041')
rep(src('src/adapters/playerDossier.js'), src('src/adapters/playerDossier1041.js'),
    'playerDossier1041')

CSP = ("default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; "
       "style-src 'unsafe-inline'; img-src data: blob:; "
       "font-src data:; media-src data: blob:; connect-src 'none'; "
       "worker-src blob:; base-uri 'none'; form-action 'none'")
rep('<meta charset="UTF-8" />',
    '<meta charset="UTF-8" />\n'
    f'<meta http-equiv="Content-Security-Policy" content="{CSP}">',
    'CSP meta')

# Engine owns the trade allowance cap: recorded legacy cap shapes win
# over the standard two, in the engine read itself, so every caller
# (hub adapter, trade desk, offseason block) sees the same number.
rep("function seasonTradeAllowance(abbr){if(state.year<=2008)return 0;"
    "return Math.max(0,2-(seasonTradeCounts()[abbr]||0))}",
    "function seasonTradeCap(abbr){const d=state.dynasty||{},"
    "raw=state.tradeAllowance??state.customTradeAllowance"
    "??d.tradeAllowance??d.tradeAllowanceByYear?.[state.year]?.[abbr]"
    "??d.tradeAllowanceByYear?.[state.year];"
    "return raw!=null&&Number.isFinite(Number(raw))"
    "?Math.max(0,Math.floor(Number(raw))):2}"
    "function seasonTradeAllowance(abbr){if(state.year<=2008)return 0;"
    "return Math.max(0,seasonTradeCap(abbr)-(seasonTradeCounts()[abbr]||0))}",
    'engine seasonTradeCap')
rep('d.midseasonDone[state.year]=(d.tradeDealsByYear[state.year]'
    '[state.userClub.abbr]||0)>=2;',
    'd.midseasonDone[state.year]=(d.tradeDealsByYear[state.year]'
    '[state.userClub.abbr]||0)>=seasonTradeCap(state.userClub.abbr);',
    'midseasonDone recorded cap')
rep(r"clubByAbbr(club)?.name||club} has already completed two trades",
    r"clubByAbbr(club)?.name||club} has already completed \${seasonTradeCap(club)} trades",
    'offseason block cap copy')
rep('tradeAllowance:abbr=>seasonTradeAllowance(abbr||state.userClub.abbr)',
    'tradeAllowance:abbr=>seasonTradeAllowance(abbr||state.userClub.abbr),'
    'tradeCap:abbr=>seasonTradeCap(abbr||state.userClub.abbr),'
    'standings:()=>Object.values(state.table||{}).sort((a,b)=>b.pts-a.pts||b.w-a.w||b.nrr-a.nrr),'
    'finalsQualification:(supplied)=>{const st=supplied||state;'
    'const recorded=st.finals?.qualifiedTopFour??st.qualifiedTopFour;'
    'if(recorded!=null)return Boolean(recorded);'
    'const pos=Number(st.regularSeasonPosition);'
    'if(!Number.isFinite(pos)||pos<=0)return null;'
    'let qualifiers=4;'
    'try{qualifiers=Number(window.GCC_RATINGS?.xiRules?.()?.finalsQualifiers??4)}catch{}'
    'return pos<=qualifiers}',
    'engine standings/tradeCap/finalsQualification reads')
rep(r'\${read.tradeAllowance()} of 2 trades left',
    r'\${read.tradeAllowance()} of \${read.tradeCap()} trades left',
    'trade desk denominator')
rep('function restoreObject(target,src){for(const [k,v] of Object.entries(src||{}))target[k]=v}',
    'function restoreObject(target,src){for(const k of Object.keys(target))delete target[k];'
    'for(const [k,v] of Object.entries(src||{}))'
    'target[k]=v&&typeof v==="object"?JSON.parse(JSON.stringify(v)):v}',
    'backup restore no inheritance, deep separation')
# New dynasty separation: reset must not carry recorded trade cap /
# finals decision / dynasty container from the previous career.
rep('    state.regularSeasonPosition = null;\n    state.finals = null;\n  }\n\n  function createRecruitState()',
    '    state.regularSeasonPosition = null;\n    state.finals = null;\n'
    '    delete state.customTradeAllowance; delete state.tradeAllowance;'
    ' delete state.qualifiedTopFour; state.dynasty = null;\n  }\n\n  function createRecruitState()',
    'new dynasty separation')
# Trade package: same player/pick on both sides is invalid, and the
# XI can never duplicate after a package trade.
rep("    if(!give.length&&!givePicks.length||!take.length&&!takePicks.length)return 'Each club must contribute a player or a pick.';",
    "    if(!give.length&&!givePicks.length||!take.length&&!takePicks.length)return 'Each club must contribute a player or a pick.';"
    "if(give.some(id=>take.includes(id)))return 'A player cannot be on both sides of a package.';",
    'package overlap guard')
rep("    if(mid){state.cpuXIs??={};refreshCpuXIs();}",
    "    state.xi=[...new Set(state.xi)];state.battingOrder=[...new Set(state.battingOrder)].filter(id=>state.xi.includes(id));"
    "if(mid){state.cpuXIs??={};refreshCpuXIs();}",
    'duplicate XI guard')
# Finals snapshot: record the qualification decision when the regular
# season finishes, so later table movement cannot rewrite it.
rep('    state.regularSeasonPosition = standings().findIndex(x => x.club.abbr === state.userClub.abbr) + 1;',
    '    state.regularSeasonPosition = standings().findIndex(x => x.club.abbr === state.userClub.abbr) + 1;'
    ' state.qualifiedTopFour = state.regularSeasonPosition <= 4;',
    'finals qualification snapshot')
rep(r"clubByAbbr(abbr).name} has already completed two trades",
    r"clubByAbbr(abbr).name} has already completed \${seasonTradeCap(abbr)} trades",
    'package block cap copy')

# PR #33 focus parity, incorporated correctly into 10.41 (PR #33
# superseded; do not merge it): shadow-root focus ring + 44px targets,
# global two-colour ring from tokens, display-label tiers 90/80/65.
shadow = list(re.finditer(r'window\.playingXiCSS=("(?:[^"\\]|\\.)*");', s))
assert len(shadow) == 1, ('playingXiCSS anchor', len(shadow))
m = shadow[0]
css = json.loads(m.group(1)) + '\n' + src('src/styles/playingXi1041.css')
s = s[:m.start(1)] + json.dumps(css) + s[m.end(1):]
rep('</style></head>', src('src/styles/shell1041.css') + '</style></head>',
    'shell1041 focus parity')
rep("    if (n >= 90) return 'Elite';\n    if (n >= 82) return 'Strong';\n"
    "    if (n >= 73) return 'Sound';\n    if (n >= 64) return 'Thin';\n"
    "    return 'Weak';",
    "    if (n >= 90) return 'Elite';\n    if (n >= 80) return 'Strong';\n"
    "    if (n >= 65) return 'Sound';\n    return 'Weak';",
    'display label tiers 90/80/65')
# Owner decision: visible advisory emergency XI. xiProblem stays ''
# (lodgable, no softlock) but engine xiAdvisory names the emergency;
# hub brief and Playing XI advisoryWarnings surface it. Advisory only.
rep('  // A historical or deliberately drafted list with no specialist must remain playable.',
    "  function userXIAdvisory(){if(userXIProblem())return '';"
    "const xi=(state.xi||[]).map(pById);if(xi.length!==11)return '';"
    "const rules=R.xiRules?R.xiRules():{keeperMinKeeping:65,minBowlingOptions:5};"
    "const notes=[];"
    "if(!xi.some(p=>Number(p?.keeping||0)>=rules.keeperMinKeeping))"
    "notes.push('no recognised wicketkeeper available');"
    "const opts=xi.filter(p=>R.bowlingWorkload(p)>0).length;"
    "const cover=xi.reduce((sum,p)=>sum+R.bowlingWorkload(p),0);"
    "if(opts<rules.minBowlingOptions||cover<20)"
    "notes.push('only '+opts+' bowling options covering '+cover+' overs');"
    "return notes.length?'Emergency XI advisory: '+notes.join('; ')"
    "+'. The match can proceed.':''}\n"
    '  // A historical or deliberately drafted list with no specialist must remain playable.',
    'engine xiAdvisory')
rep('xiProblem:()=>userXIProblem(),',
    'xiProblem:()=>userXIProblem(),xiAdvisory:()=>userXIAdvisory(),',
    'xiAdvisory read')
rep("    if (selectedCount > 0 && bowlingOptions != null && rules?.minBowlingOptions != null && bowlingOptions < rules.minBowlingOptions) {",
    "    const engineAdvisory = (() => { try { return String(X?.read?.xiAdvisory?.() || ''); } catch { return ''; } })();\n"
    "    if (engineAdvisory) advisoryWarnings.push(engineAdvisory);\n"
    "    if (selectedCount > 0 && bowlingOptions != null && rules?.minBowlingOptions != null && bowlingOptions < rules.minBowlingOptions) {",
    'XI sheet visible emergency advisory')

rep('state.regularSeasonPosition=null;state.finals=null;state.xi=[];',
    'state.regularSeasonPosition=null;state.finals=null;delete state.qualifiedTopFour;state.xi=[];',
    'clear qualification snapshot on season change')
rep("    const advisory = !vm.desk.problem && vm.desk.openQuestion\n"
    "      ? `<div class=\"gxi-callout gxi-callout-advisory\" role=\"status\"><strong class=\"gxi-callout-title\">${esc(vm.desk.advisoryTitle || 'Next match')}</strong><p class=\"m-0\">${esc(vm.desk.openQuestion)}</p></div>`\n"
    "      : '';",
    "    const warnings = !vm.desk.problem && rail.advisoryWarnings?.length\n"
    "      ? `<div class=\"gxi-callout gxi-callout-advisory\" role=\"status\"><strong class=\"gxi-callout-title\">Selection advisory</strong>${rail.advisoryWarnings.map((w) => `<p class=\"m-0\">${esc(w)}</p>`).join('')}</div>`\n"
    "      : '';\n"
    "    const advisory = warnings + (!vm.desk.problem && vm.desk.openQuestion\n"
    "      ? `<div class=\"gxi-callout gxi-callout-advisory\" role=\"status\"><strong class=\"gxi-callout-title\">${esc(vm.desk.advisoryTitle || 'Next match')}</strong><p class=\"m-0\">${esc(vm.desk.openQuestion)}</p></div>`\n"
    "      : '');",
    'rail renders advisoryWarnings')

rep('Unified 10.40 / QA + Accessibility', 'Unified 10.41 / Remainders',
    'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
