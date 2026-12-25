"""Build 10.40 from 10.39: Roadmap Phase 4 game-logic QA + Phase 5 a11y.

Engine xiProblem now enforces bowling cover (20 legal overs) and a
recognised keeper by keeping rating, one tier scale (90/80/65) and one
form vocabulary, skip link/heading guarantee, global error surface,
save-size warning, 44px table/selector targets, forced-colours.
Frozen prior releases untouched.
"""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.39.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.40.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b, 1)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


# Keeper decision: recognised = keeping >= xiRules.keeperMinKeeping (65),
# whatever the role label. A WK-BAT with keeping 0 no longer counts. If no
# squad member reaches the bar the emergency-keeper route still applies,
# so a deliberately drafted list stays playable.
# Bowling cover: the XI must be able to bowl 20 legal overs. Workload is
# capped at 4 per bowler, so cover >= 20 also guarantees >= 5 options
# (xiRules.minBowlingOptions). Engine owns both thresholds.
rep(
    "if(!xi.some(id=>isKeeper(pById(id)))&&roster(state.userClub.abbr).some(isKeeper))"
    "return 'Select a recognised wicketkeeper before the next match.';return ''}",
    "const rules=R.xiRules?R.xiRules():{keeperMinKeeping:65,minBowlingOptions:5};"
    "const recognised=p=>Number(p?.keeping||0)>=rules.keeperMinKeeping;"
    "if(!xi.some(id=>recognised(pById(id)))&&roster(state.userClub.abbr).some(recognised))"
    "return 'Select a recognised wicketkeeper before the next match.';"
    "const cover=xi.reduce((sum,id)=>sum+R.bowlingWorkload(pById(id)),0);"
    "const options=xi.filter(id=>R.bowlingWorkload(pById(id))>0).length;"
    "if(cover<20||options<rules.minBowlingOptions)"
    "return 'Name at least '+rules.minBowlingOptions+' bowling options covering 20 overs before the next match.';"
    "return ''}",
    'xiProblem keeper + bowling cover',
)

# One tier scale: canonical 90/80/65 everywhere (UI elite/good/fair/low;
# engine grade names elite/strong/sound/weak map 1:1). Was 90/82/73/64.
rep(
    "X.ratingBand=n=>n>=90?'elite':n>=82?'strong':n>=73?'sound':n>=64?'thin':'weak';",
    "X.ratingBand=n=>n>=90?'elite':n>=80?'strong':n>=65?'sound':'weak';",
    'ratingBand canonical tiers',
)
rep(
    "function grade(n){return n>=90?'elite':n>=82?'strong':n>=73?'sound':n>=64?'thin':'weak';}",
    "function grade(n){return n>=90?'elite':n>=80?'strong':n>=65?'sound':'weak';}",
    'grade canonical tiers',
)

# One form vocabulary: >=2 In form, >=1 Finding rhythm, <=-1 Quiet spell,
# <=-2 Searching for form, else Steady. Matchday copy aligned to dossier.
rep(
    "return f>=2?'Hot':f<=-2?'Cold':f>=1?'In form':f<=-1?'Quiet':'Steady';",
    "return f>=2?'In form':f>=1?'Finding rhythm':f<=-2?'Searching for form':f<=-1?'Quiet spell':'Steady';",
    'form vocabulary unified',
)

rep('Unified 10.39 / Secondary Screens', 'Unified 10.40 / QA + Accessibility', 'build label')
rep('<meta charset="UTF-8" />',
    '<meta charset="UTF-8" />\n<meta name="theme-color" content="#0c151c">', 'theme-color')

marker = '</body>'
assert s.count(marker) == 1, 'body close marker'
s = s.replace(marker,
              '<style>' + src('src/styles/shell1040.css') + '</style>'
              '<script>' + src('src/adapters/qa1040.js') + '</script>' + marker, 1)

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
