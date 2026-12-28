"""Build 10.46 from 10.45: Phase 6 slice 2, qualification authority.

Closes the trivial PR #34 architecture note: the engine qualification
snapshot is the single authority. Previously the UI wrote
state.qualifiedTopFour from its own standings/position comparison and
the engine read trusted any truthy recorded value, so a crafted save
with qualifiedTopFour:"false" (or 1/{}) counted as qualified, and the
Season Hub fallback repeated the same truthiness read.

10.46:
- Engine GCC8.read.finalsQualification(): a recorded decision counts
  only when it is a real boolean; anything else falls through to the
  recorded regular-season position vs the engine qualifier count.
  Unknown position still returns null (never invents a decision).
- UI qualifiedForFinals() delegates to the engine read; its fallback
  is strict-boolean only.
- finishRegularSeason() clears any stale snapshot, then records the
  engine decision (position comparison only if the engine returns
  null, i.e. position unknown -- preserved legacy behaviour).
- Season Hub adapter fallback is strict-boolean only, else null.
- Excluded club (CodeRabbit Verify, PR #46): the Dynasty
  proceedPostSeason wrapper resolved the CPU finals offscreen, then
  routed the non-qualifier to the Finals Bracket first, although
  every entry point labels that action "Season Review". It now
  resolves the CPU finals (so champion/archive are known) and opens
  the Season Review directly.
No save format change: legit saves already store a boolean.
"""
from pathlib import Path
import hashlib
ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.45.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.46.html'
s = BASE.read_text(encoding='utf-8')

def rep(a, b, label):
    global s
    assert s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)

rep(
    'finalsQualification:(supplied)=>{const st=supplied||state;'
    'const recorded=st.finals?.qualifiedTopFour??st.qualifiedTopFour;'
    'if(recorded!=null)return Boolean(recorded);'
    'const pos=Number(st.regularSeasonPosition);'
    'if(!Number.isFinite(pos)||pos<=0)return null;'
    'return pos<=finalsQualifierCount()}',
    'finalsQualification:(supplied)=>{const st=supplied||state;'
    'const recorded=st.finals?.qualifiedTopFour??st.qualifiedTopFour;'
    'if(typeof recorded==="boolean")return recorded;'
    'const pos=Number(st.regularSeasonPosition);'
    'if(!Number.isFinite(pos)||pos<=0)return null;'
    'return pos<=finalsQualifierCount()}',
    'engine finalsQualification strict boolean')

rep(
    'function qualifiedForFinals(){if(state.qualifiedTopFour!=null)'
    'return Boolean(state.qualifiedTopFour);'
    'const p=Number(state.regularSeasonPosition);'
    'return Number.isFinite(p)&&p>0?p<=finalsQualifierCount():false}',
    'function qualifiedForFinals(){'
    'try{const d=window.GCC8?.read?.finalsQualification?.();'
    'if(typeof d==="boolean")return d}catch{}'
    'if(typeof state.qualifiedTopFour==="boolean")'
    'return state.qualifiedTopFour;'
    'const p=Number(state.regularSeasonPosition);'
    'return Number.isFinite(p)&&p>0?p<=finalsQualifierCount():false}',
    'UI qualifiedForFinals delegates to engine')

rep(
    'state.qualifiedTopFour = state.regularSeasonPosition <= finalsQualifierCount();',
    'delete state.qualifiedTopFour;'
    ' state.qualifiedTopFour = (()=>{'
    'try{const d=window.GCC8?.read?.finalsQualification?.();'
    'if(typeof d==="boolean")return d}catch{}'
    'return state.regularSeasonPosition <= finalsQualifierCount()})();',
    'snapshot recorded from engine decision')

rep(
    'return recorded == null ? null : Boolean(recorded);',
    'return typeof recorded === "boolean" ? recorded : null;',
    'season hub fallback strict boolean')

rep(
    "G.proceedPostSeason=(...args)=>{if(state.round>=14&&"
    "(state.regularSeasonPosition||99)>4){"
    "G.resolveCpuFinalsOffscreen?.();"
    "if(state.finals){specialGo('finals');return}"
    "return G.openSeasonReview()}",
    "G.proceedPostSeason=(...args)=>{if(state.round>=14&&"
    "(state.regularSeasonPosition||99)>4){"
    "G.resolveCpuFinalsOffscreen?.();"
    "return G.openSeasonReview()}",
    'excluded club opens Season Review, not Finals Bracket')

rep('Unified 10.45 / Phase 6 slice 1',
    'Unified 10.46 / Phase 6 slice 2', 'label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
