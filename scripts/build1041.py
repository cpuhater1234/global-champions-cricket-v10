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
import hashlib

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
    'finalsQualification:()=>{'
    'const recorded=state.finals?.qualifiedTopFour??state.qualifiedTopFour;'
    'if(recorded!=null)return Boolean(recorded);'
    'const pos=Number(state.regularSeasonPosition);'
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
    'for(const [k,v] of Object.entries(src||{}))target[k]=v}',
    'backup restore no inheritance')
rep(r"clubByAbbr(abbr).name} has already completed two trades",
    r"clubByAbbr(abbr).name} has already completed \${seasonTradeCap(abbr)} trades",
    'package block cap copy')

rep('Unified 10.40 / QA + Accessibility', 'Unified 10.41 / Remainders',
    'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
