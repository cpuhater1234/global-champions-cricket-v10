from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.30.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.31.html'
s = BASE.read_text(encoding='utf-8')
sel_desk = "SELECTORS' DESK"
assert s.count(sel_desk) == 1, (sel_desk, s.count(sel_desk))


def rep(a, b, label=''):
    global s
    assert a and s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b)


def src(p):
    return (ROOT / p).read_text(encoding='utf-8')


rep(src('src/adapters/playingXiSheet1029.js'), src('src/adapters/playingXiSheet1031.js'), 'sheet source')
# The header already names the season and club.
rep('a.jsxs("div",{className:l.eyebrowRow,children:[a.jsx("span",{className:l.eyebrowDot}),a.jsx("span",{children:[p,g].filter(Boolean).join(" · ")})]}),a.jsx("h1",{children:h})',
    'a.jsx("h1",{children:h})', 'season eyebrow')
# Header and crest fallbacks for a missing or invalid club colour: token, not
# green or a raw hex. Wn validates before any colour maths, so a token string
# is never parsed as a hex colour.
rep("colour:presentationClub.c||'#193d31',ink:",
    "colour:/^#[0-9a-f]{6}$/i.test(presentationClub.c||'')?presentationClub.c:'var(--gcc-line-600)',ink:",
    'header club fallback')
rep('colour:r="#1b6b45",size:', 'colour:r="var(--gcc-line-600)",size:', 'crest default')
rep('function Wn(e){const t=String(e||"#1b6b45").replace("#","");if(t.length!==6)return"#ffffff";',
    'function Wn(e){const t=String(e||"").replace("#","");if(!/^[0-9a-f]{6}$/i.test(t))return"#ffffff";',
    'ink default')
# Deliberate raw-hex exception: pure black dark ink clears 4.5:1 for light
# club colours, and st's overlay branch key changes with it.
rep('return .2126*r+.7152*n+.0722*i>.179?"#0c151c":"#ffffff"',
    'return .2126*r+.7152*n+.0722*i>.179?"#000000":"#ffffff"',
    'dark ink')
rep('d=i==="#0c151c"', 'd=i==="#000000"', 'crest overlay key')
rep('Unified 10.30 / Review Fixes', 'Unified 10.31 / Shell & Club Identity', 'build label')
head, sep, tail = s.rpartition('</body>')
assert sep
s = head + '<style>' + src('src/styles/shell1031.css') + '</style>' + sep + tail

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
