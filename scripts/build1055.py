"""Build 10.55 from 10.54: label stand-in keeper as Emergency WK."""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.54.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.55.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


rep('Emergency keeper', 'Emergency WK', 'keeper label')
rep(
    "<span>KEEPER</span><strong>${rail.keeperName ? esc(rail.keeperName) "
    ": esc(rail.keeperLabel || 'No keeper')}</strong>",
    "<span>KEEPER</span><strong>${rail.keeperName ? "
    "(rail.keeperLabel && rail.keeperLabel.startsWith('Emergency WK') ? "
    "`${esc(rail.keeperName)} · ${esc(rail.keeperLabel)}` : "
    "esc(rail.keeperName)) : esc(rail.keeperLabel || 'No keeper')}</strong>",
    'keeper rail label',
)
rep('Unified 10.54 / Deterministic recommended XI',
    'Unified 10.55 / Emergency WK label', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
