"""Build 10.51 from 10.50: live-only finals context guard."""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.50.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.51.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


rep('Unified 10.50 / Ladder and Draft Pool fit',
    'Unified 10.51 / Finals context isolation', 'build label')
old_finals = (ROOT / 'src/adapters/finals.js').read_text(encoding='utf-8')
new_finals = (ROOT / 'src/adapters/finals1051.js').read_text(encoding='utf-8')
rep(old_finals, new_finals, 'finals1051 adapter')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
