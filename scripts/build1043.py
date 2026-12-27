"""Build 10.43 from 10.42: audit remainders.

- Playing XI keeper advisory said once. 10.41 stacked three copies:
  the adapter warning, the engine xiAdvisory injected into the same
  rail, and a Keeper advisory callout replacing Next match. The
  adapter warning is now the single XI copy (it names the emergency
  keeper and that the match can proceed); the engine advisory still
  surfaces in the Season Hub brief, and Next match is restored.
- Fixture Scorecard buttons right-align in one column (shell1043).
Frozen prior releases untouched.
"""
from pathlib import Path
import hashlib
ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.42.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.43.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


# Drop the 10.41 engine-advisory injection so the 10.33 adapter text
# matches again, then swap in the 10.43 adapter.
rep("    const engineAdvisory = (() => { try { return String(X?.read?.xiAdvisory?.() || ''); } catch { return ''; } })();\n"
    "    if (engineAdvisory) advisoryWarnings.push(engineAdvisory);\n",
    '', 'drop duplicate engine advisory in XI rail')
rep(src('src/adapters/playingXi1033.js'),
    src('src/adapters/playingXi1043.js'), 'playingXi1043')
css = src('src/styles/shell1043.css')
rep('</head>', f'<style>{css}</style></head>', 'shell1043')
rep('Unified 10.42 / Audit polish', 'Unified 10.43 / Advisory dedupe',
    'build label')
OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
