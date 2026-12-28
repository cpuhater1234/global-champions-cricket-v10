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
- finishRegularSeason() clears any stale snapshot (both
  state.qualifiedTopFour and state.finals.qualifiedTopFour, so a
  stale boolean in either place cannot decide the new season), then
  records the engine decision (position comparison only if the
  engine returns null, i.e. position unknown -- preserved legacy
  behaviour).
- Season Hub adapter fallback is strict-boolean only, else null.
- Excluded club (CodeRabbit Verify, PR #46): the Dynasty
  proceedPostSeason wrapper resolved the CPU finals offscreen, then
  routed the non-qualifier to the Finals Bracket first, although
  every entry point labels that action "Season Review". It now
  resolves the CPU finals (so champion/archive are known) and opens
  the Season Review directly.
- Engine-decision routing (PR #46 final findings): that wrapper
  keyed off regularSeasonPosition > 4, so a restored engine decision
  of qualified=true at 6th (hub label "Enter Finals") was routed to
  Season Review and archived instead. The wrapper now routes on
  GCC8.read.finalsQualification() === false only; a recorded true
  enters the Finals whatever the position, and no archive runs.
  The matchday hub view-model, season-complete banner/button,
  review title and campaign race label likewise read the engine
  decision instead of position <= 4.
- Archive/review/seed text (PR #46 CodeRabbit minors):
  archiveSeason() finalsApp, the season-review outcome/mood/title
  and userFinalsMatchPending() derived finals appearance from
  position <= 4, so a recorded qualifier at 6th archived as
  no-finals (and a recorded non-qualifier in the top four as a
  finals appearance). They now read the engine decision, position
  only as fallback. Finals copy likewise called the bracket seed
  the finishing position ("You finished 4th" for a 6th-place
  qualifier seeded 4th; seed 0 "0th" for a non-qualifier):
  renderFinals() now says "seeded" for qualifiers and the real
  regular-season position for non-qualifiers, and
  finalsSeasonContext() describes seeds as seeds.
- Power Surge round 14 (PR #46 CodeRabbit minor):
  resimulatePowerSurge() refreshed regularSeasonPosition after a
  round-14 re-simulation but left the recorded qualification
  snapshot stale, so the engine decision could contradict the
  new ladder. It now clears both snapshots and re-records the
  engine decision, exactly as finishRegularSeason() does.
- Bracket seeding (PR #46 P1): prepareFinals() and
  resolveCpuFinalsOffscreen() seeded finals.top from the first
  four standings rows, so a recorded qualified=true at 6th entered
  a bracket that excluded the user club (seed 0, no semi), and a
  recorded false inside the top four would have played the CPU
  finals anyway. finalsBracketTop() now honours the recorded
  engine decision both ways: a qualifier outside the top four
  takes the 4th seed (displacing 4th), a non-qualifier inside it
  is removed and the next club promoted as 4th seed. No recorded
  decision: plain top four, unchanged.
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
    'if(state.finals)delete state.finals.qualifiedTopFour;'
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
    "window.GCC8?.read?.finalsQualification?.()===false){"
    "G.resolveCpuFinalsOffscreen?.();"
    "return G.openSeasonReview()}",
    'post-season routing follows the engine decision: '
    'non-qualifier opens Season Review, recorded qualifier '
    '(even 6th) enters Finals and is not archived')

# Same decision, every display: the matchday hub view-model, the
# legacy season-complete banner, the review title and the campaign
# race label all keyed qualification off position <= 4, contradicting
# a recorded engine decision (qualified=true at 6th showed
# "Eliminated" / "Season Review" while the adapter said Enter Finals).
rep(
    'qualified:s.regularSeasonPosition<=4,overview:X.campaignOverview(),',
    'qualified:(()=>{try{const d=window.GCC8?.read?'
    '.finalsQualification?.();if(typeof d==="boolean")return d}'
    'catch{}return s.regularSeasonPosition<=4})(),'
    'overview:X.campaignOverview(),',
    'matchday hub qualified follows engine decision')

rep(
    "${s.regularSeasonPosition<=4?'Finals await.':'Your season is complete.'}",
    "${window.GCC8?.read?.finalsQualification?.()===true?"
    "'Finals await.':'Your season is complete.'}",
    'season-complete banner follows engine decision')

rep(
    "btn(s.regularSeasonPosition<=4?'Enter finals':'View finals',"
    "'postSeason',[],'g8primary')",
    "btn(window.GCC8?.read?.finalsQualification?.()===true?"
    "'Enter finals':'View finals','postSeason',[],'g8primary')",
    'season-complete button follows engine decision')

rep(
    "title:won?'Champions.':s.regularSeasonPosition<=4?"
    "'A finals campaign.':'The season closes.',",
    "title:won?'Champions.':window.GCC8?.read?"
    ".finalsQualification?.()===true?"
    "'A finals campaign.':'The season closes.',",
    'review title follows engine decision')

rep(
    "const recent=s.results.slice(-5).map(r=>({round:r.round,"
    "noResult:r.status==='noResult',won:r.winner?.abbr===s.userClub.abbr,"
    "margin:r.marginText||''}));\n"
    "  return {played,position:played?ordinal:'–',race,",
    "const recent=s.results.slice(-5).map(r=>({round:r.round,"
    "noResult:r.status==='noResult',won:r.winner?.abbr===s.userClub.abbr,"
    "margin:r.marginText||''}));\n"
    "  const decided=s.round>=14?window.GCC8?.read?"
    ".finalsQualification?.():null;\n"
    "  return {played,position:played?ordinal:'–',"
    "race:decided===true?'Finals qualified':"
    "decided===false?'Eliminated':race,",
    'campaign race label follows engine decision at season end')

rep(
    "  function prepareFinals() {\n"
    "    const top = standings().slice(0, 4).map(x => x.club);",
    "  function finalsBracketTop() {\n"
    "    const rows = standings().map(x => x.club);\n"
    "    let top = rows.slice(0, 4);\n"
    "    let decided = null;\n"
    "    try { decided = window.GCC8?.read?.finalsQualification?.(); }"
    " catch {}\n"
    "    if (typeof decided !== \"boolean\")"
    " decided = qualifiedForFinals();\n"
    "    const me = state.userClub.abbr;\n"
    "    const inTop = top.some(c => c.abbr === me);\n"
    "    if (decided && !inTop) {\n"
    "      const mine = rows.find(c => c.abbr === me);\n"
    "      if (mine) top = [...top.slice(0, 3), mine];\n"
    "    } else if (!decided && inTop) {\n"
    "      const next = rows.find(c => c.abbr !== me &&"
    " !top.some(t => t.abbr === c.abbr));\n"
    "      if (next) top = [...top.filter(c => c.abbr !== me), next];\n"
    "    }\n"
    "    return top;\n"
    "  }\n\n"
    "  function prepareFinals() {\n"
    "    const top = finalsBracketTop();",
    'bracket seeding honours recorded qualified decision (user in)')

rep(
    "    const top = standings().slice(0, 4).map(x => x.club);\n"
    "    if (top.length !== 4) return null;",
    "    const top = finalsBracketTop();\n"
    "    if (top.length !== 4) return null;",
    'CPU finals seeding honours recorded non-qualifier (user out)')

rep(
    'const finalsApp=pos <= finalsQualifierCount();',
    'const finalsApp=(()=>{try{const d=window.GCC8?.read?'
    '.finalsQualification?.();if(typeof d==="boolean")return d}'
    'catch{}return pos <= finalsQualifierCount()})();',
    'archive finalsApp follows engine decision')

rep(
    "    const woodenSpoon = pos === 8;\n"
    "    const outcome = champion ? 'Champions' : runnerUp ?"
    " 'Grand Finalist' : pos <= finalsQualifierCount() ?"
    " 'Semi-finalist' : pos===8 ? 'Wooden Spoon' : 'Missed finals';",
    "    const woodenSpoon = pos === 8;\n"
    "    const qualified = (()=>{try{const d=window.GCC8?.read?"
    ".finalsQualification?.();if(typeof d===\"boolean\")return d}"
    "catch{}return pos <= finalsQualifierCount()})();\n"
    "    const outcome = champion ? 'Champions' : runnerUp ?"
    " 'Grand Finalist' : qualified ?"
    " 'Semi-finalist' : pos===8 ? 'Wooden Spoon' : 'Missed finals';",
    'review outcome follows engine decision')

rep(
    "const mood=champion?'champion':runnerUp?'runner-up':"
    "woodenSpoon?'wooden-spoon':pos <= finalsQualifierCount()?"
    "'finalist':pos === finalsQualifierCount() + 1?"
    "'near-miss':'midtable';",
    "const mood=champion?'champion':runnerUp?'runner-up':"
    "woodenSpoon?'wooden-spoon':qualified?"
    "'finalist':pos === finalsQualifierCount() + 1?"
    "'near-miss':'midtable';",
    'review mood follows engine decision')

rep(
    "woodenSpoon ? 'Why it finished eighth.' :"
    " pos <= finalsQualifierCount() ?"
    " 'Where the semi-final got away.' :",
    "woodenSpoon ? 'Why it finished eighth.' :"
    " qualified ?"
    " 'Where the semi-final got away.' :",
    'review title follows engine decision')

rep(
    "if(!f)return state.round>=14&&"
    "(state.regularSeasonPosition||99)<=4;",
    "if(!f)return state.round>=14&&"
    "window.GCC8?.read?.finalsQualification?.()===true;",
    'pending finals XI check follows engine decision')

rep(
    r"        ? \`You finished \${ordinal(seed)}. One loss ends"
    r" the season. Your semi-final is against \${opp.name}.\`"
    "\n"
    r"        : \`You finished \${ordinal(seed)}, outside the"
    r" top four. Follow the semi-finals and Grand Final below.\`;",
    r"        ? \`You are seeded \${ordinal(seed)}. One loss ends"
    r" the season. Your semi-final is against \${opp.name}.\`"
    "\n"
    r"        : \`You finished"
    r" \${ordinal(state.regularSeasonPosition || seed)},"
    r" outside the finals. Follow the semi-finals and Grand"
    r" Final below.\`;",
    'finals intro: seed is not finishing position')

rep(
    r"    const seedLine=aSeed&&bSeed ? \`"
    r"\${a.name} finished \${ordinal(aSeed)}; "
    r"\${b.name} finished \${ordinal(bSeed)}.\` : '';",
    r"    const seedLine=aSeed&&bSeed ? \`"
    r"\${a.name} are seeded \${ordinal(aSeed)}; "
    r"\${b.name} are seeded \${ordinal(bSeed)}.\` : '';",
    'finals context: seeds described as seeds')

rep(
    '      if(oldResult.round===14)'
    'state.regularSeasonPosition=newResult.ladderAfter;',
    '      if(oldResult.round===14){'
    'state.regularSeasonPosition=newResult.ladderAfter;'
    'delete state.qualifiedTopFour;'
    'if(state.finals)delete state.finals.qualifiedTopFour;'
    'state.qualifiedTopFour=(()=>{try{const d=window.GCC8?.read?'
    '.finalsQualification?.();if(typeof d==="boolean")return d}'
    'catch{}return state.regularSeasonPosition'
    ' <= finalsQualifierCount()})();}',
    'Power Surge round-14 re-sim refreshes qualification')

rep('Unified 10.45 / Phase 6 slice 1',
    'Unified 10.46 / Phase 6 slice 2', 'label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
