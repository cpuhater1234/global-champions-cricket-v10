"""Build 10.47 from 10.46: Phase 6 slice 3, GameHost boundary.

First safe GameHost extraction: a frozen window.GCCGameHost host
object (src/adapters/gameHost1047.js, contract contracts/GameHost.ts)
delegating routes/view-models/actions to the slice-1 route registry
bridge and emitting route/action events. No game rules, state, save
format or screen behaviour change; screens still run as before, the
boundary is available for incremental conversion.
"""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.46.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.47.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


host = (ROOT / 'src/adapters/gameHost1047.js').read_text(encoding='utf-8')
assert '</script' not in host
# Registry + bridge scripts sit immediately before </body> (build1045);
# GameHost must load after them so GCCRoutes exists at wrap time.
rep('</body>', f'<script>{host}</script></body>', 'game host')
rep('Unified 10.46 / Phase 6 slice 2',
    'Unified 10.47 / Phase 6 slice 3', 'label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
