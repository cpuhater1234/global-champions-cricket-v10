"""Build GCC-Unified-10.33 from 10.32.

Engine ownership: one club resolver, engine xiRules read, Match Sheet
presentation colour + color-mix fallback, token colour maths, PR #20
carry-overs (diagonal overlay, neutral base, accent clamp token, CSS drift).
Frozen 10.26-10.32 sources/releases untouched; exact count==1 anchors.
"""
from pathlib import Path
import hashlib, json, re

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.32.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.33.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


# Engine-owned XI thresholds: expose the engine's existing cutoffs as a read.
# Keeper 65 mirrors isKeeper in the same chunk; bowling-options 5 mirrors the
# profile attack-shape penalty; out-of-role 88 is the battingPositionFit step.
rep(
    'return {isKeeper,profile,grade,explanation,playerDraftValue,roleFit,battingOrder,battingPositionFit,battingRoleBand,bowlingWorkload,bowlingUsagePrior,oversCapacity,trustedOversCapacity,battingResourceScore,bowlingStyle,batPhaseScore,bowlPhaseScore,formExecution,conditionMatchup};',
    'return {isKeeper,profile,grade,explanation,playerDraftValue,roleFit,battingOrder,battingPositionFit,battingRoleBand,bowlingWorkload,bowlingUsagePrior,oversCapacity,trustedOversCapacity,battingResourceScore,bowlingStyle,batPhaseScore,bowlPhaseScore,formExecution,conditionMatchup,xiRules:()=>({xiLimit:11,keeperMinKeeping:65,minBowlingOptions:5,outOfRoleFitBelow:88,finalsQualifiers:4})};',
    'engine xiRules read',
)

# One club resolver loads with Season Hub (earliest adapter), then Live
# Matchday and Playing XI consume it. No adapter re-derives club identity.
rep(src('src/adapters/seasonHub1030.js'),
    src('src/adapters/clubResolver1033.js') + '\n' + src('src/adapters/seasonHub1033.js'),
    'resolver + seasonHub1033')
rep(src('src/adapters/liveMatchday.js'), src('src/adapters/liveMatchday1033.js'), 'liveMatchday1033')
rep(src('src/adapters/playingXi1029.js'), src('src/adapters/playingXi1033.js'), 'playingXi1033')
rep(src('src/adapters/playingXiSheet1032.js'), src('src/adapters/playingXiSheet1033.js'), 'sheet1033')

# Rajasthan diagonal-band ink: soften the dark crest overlay so black ink
# over the band clears 4.5:1 with margin (was ~4.35:1 at 0.08 alpha over
# #ea1a85; 0.02 gives ~4.84:1, and plain pink fallback ~4.98:1).
rep('c=d?"rgba(12, 21, 28, 0.08)"', 'c=d?"rgba(12, 21, 28, 0.02)"', 'crest diagonal overlay')

# Shadow CSS: append tokenised type/tracking overrides to playingXiCSS.
m = re.search(r'window\.playingXiCSS=("(?:[^"\\]|\\.)*");', s)
assert m, 'playingXiCSS anchor'
css = json.loads(m.group(1)) + '\n' + src('src/styles/playingXi1033.css')
s = s[:m.start(1)] + json.dumps(css) + s[m.end(1):]

rep('Unified 10.32 / Interaction & Team Analysis', 'Unified 10.33 / Engine Ownership', 'build label')

shell1032 = src('src/styles/shell1032.css')
marker = '<style>' + shell1032 + '</style></body>'
assert s.count(marker) == 1, 'shell1032 marker'
s = s.replace(marker, '<style>' + shell1032 + '</style><style>' + src('src/styles/shell1033.css') + '</style></body>', 1)

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
