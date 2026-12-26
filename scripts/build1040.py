"""Build 10.40 from 10.39: Roadmap Phase 4 game-logic QA + Phase 5 a11y.

Engine xiProblem now enforces bowling cover (20 legal overs) and a
recognised keeper by keeping rating, one tier scale (90/80/65) and one
form vocabulary, skip link/heading guarantee, global error surface,
save-size warning, 44px table/selector targets, forced-colours.
Frozen prior releases untouched.
"""
from pathlib import Path
import hashlib, json, re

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
# whatever the role label. A WK-BAT with keeping 0 no longer counts.
# Bowling cover: the XI must be able to bowl 20 legal overs with at
# least xiRules.minBowlingOptions options. Engine owns both thresholds.
# Emergency routes (no softlock): enforcement only bites when the
# *available* (non-OUT) squad can actually comply. If injuries leave no
# recognised keeper available, or fewer than 5 bowling options / under
# 20 overs of cover in the whole available squad, the best XI the user
# can name stays lodgable -- emergency keeper / part-timers bowl, as the
# match model already falls back to eligible non-keepers. Feasibility is
# checked exactly enough: for each available recognised keeper (or none),
# keeper + highest-workload options + highest-workload fill maximises
# cover among XIs meeting the keeper and option-count constraints.
rep(
    "if(!xi.some(id=>isKeeper(pById(id)))&&roster(state.userClub.abbr).some(isKeeper))"
    "return 'Select a recognised wicketkeeper before the next match.';return ''}",
    "const rules=R.xiRules?R.xiRules():{keeperMinKeeping:65,minBowlingOptions:5};"
    "const recognised=p=>Number(p?.keeping||0)>=rules.keeperMinKeeping;"
    "const available=roster(state.userClub.abbr).filter(healthyForSelection);"
    "if(!xi.some(id=>recognised(pById(id)))&&available.some(recognised))"
    "return 'Select a recognised wicketkeeper before the next match.';"
    "const coverOf=ps=>ps.reduce((sum,p)=>sum+R.bowlingWorkload(p),0);"
    "const optionsOf=ps=>ps.filter(p=>R.bowlingWorkload(p)>0).length;"
    "const named=xi.map(pById);"
    "if(coverOf(named)<20||optionsOf(named)<rules.minBowlingOptions){"
    "const byWorkload=available.slice().sort((a,b)=>R.bowlingWorkload(b)-R.bowlingWorkload(a));"
    "const keepers=available.filter(recognised);"
    "const feasible=(keepers.length?keepers:[null]).some(keeper=>{"
    "const picked=keeper?[keeper]:[];"
    "for(const p of byWorkload){if(picked.length>=1+rules.minBowlingOptions)break;"
    "if(!picked.includes(p)&&R.bowlingWorkload(p)>0)picked.push(p)}"
    "for(const p of byWorkload){if(picked.length>=11)break;if(!picked.includes(p))picked.push(p)}"
    "return picked.length===11&&coverOf(picked)>=20&&optionsOf(picked)>=rules.minBowlingOptions});"
    "if(feasible)return 'Name at least '+rules.minBowlingOptions+' bowling options covering 20 overs before the next match.'}"
    "return ''}",
    'xiProblem keeper + bowling cover + emergency routes',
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
# Display-label helper still carried the old five-tier cuts and "Thin".
# Exact-match anchor: stop if it appears 0 or more than 1 time.
display_tier_helper = (
    "    if (n >= 90) return 'Elite';\n"
    "    if (n >= 82) return 'Strong';\n"
    "    if (n >= 73) return 'Sound';\n"
    "    if (n >= 64) return 'Thin';\n"
    "    return 'Weak';"
)
assert s.count(display_tier_helper) == 1, (
    'display label tier helper anchor count', s.count(display_tier_helper))
rep(
    display_tier_helper,
    "    if (n >= 90) return 'Elite';\n"
    "    if (n >= 80) return 'Strong';\n"
    "    if (n >= 65) return 'Sound';\n"
    "    return 'Weak';",
    'display label tiers 90/80/65 (Thin removed)',
)

# One form vocabulary: >=2 In form, >=1 Finding rhythm, <=-1 Quiet spell,
# <=-2 Searching for form, else Steady. Matchday copy aligned to dossier.
rep(
    "return f>=2?'Hot':f<=-2?'Cold':f>=1?'In form':f<=-1?'Quiet':'Steady';",
    "return f>=2?'In form':f>=1?'Finding rhythm':f<=-2?'Searching for form':f<=-1?'Quiet spell':'Steady';",
    'form vocabulary unified',
)

# Icon fallback: keep expression escaped so missing names do not emit >undefined</svg>.
rep(
    '${P[name]||P.cricket}',
    r'\${P[name]||P.cricket}',
    'icon fallback escape',
)

rep('Unified 10.39 / Secondary Screens', 'Unified 10.40 / QA + Accessibility', 'build label')
rep('<meta charset="UTF-8" />',
    '<meta charset="UTF-8" />\n<meta name="theme-color" content="#0c151c">', 'theme-color')

# Mirror QA/a11y rules into the Playing XI shadow root: global styles
# cannot cross the shadow boundary, so append to the injected CSS bundle.
shadow_css_anchors = list(re.finditer(r'window\.playingXiCSS=("(?:[^"\\]|\\.)*");', s))
assert len(shadow_css_anchors) == 1, (
    'playingXiCSS anchor count', len(shadow_css_anchors))
m = shadow_css_anchors[0]
shadow_css = json.loads(m.group(1)) + '\n' + src('src/styles/playingXi1040.css')
s = s[:m.start(1)] + json.dumps(shadow_css) + s[m.end(1):]

marker = '</body>'
assert s.count(marker) == 1, 'body close marker'
s = s.replace(marker,
              '<style>' + src('src/styles/shell1040.css') + '</style>'
              '<script>' + src('src/adapters/qa1040.js') + '</script>' + marker, 1)

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
