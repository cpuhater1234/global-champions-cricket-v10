"""Build 10.45 from 10.44: Phase 6 slice 1 + PR #25 pill remainder."""
from pathlib import Path
import hashlib, json
ROOT=Path('.');BASE=ROOT/'releases/playable/GCC-Unified-10.44.html'
OUT=ROOT/'releases/playable/GCC-Unified-10.45.html'
s=BASE.read_text(encoding='utf-8')
def rep(a,b,label):
    global s;assert s.count(a)==1,(label,s.count(a));s=s.replace(a,b,1)
reg=(ROOT/'src/adapters/routeRegistry1045.js').read_text(encoding='utf-8')
bridge=(ROOT/'src/adapters/routeBridge1045.js').read_text(encoding='utf-8')
assert '</script' not in reg+bridge
rep('</body>',f'<script>{reg}\n{bridge}</script></body>','route registry')
css=(ROOT/'src/styles/playingXi1045.css').read_text(encoding='utf-8')
# append to playingXiCSS string: anchor on its closing assignment marker
anchor='.gxi-form-positive::before,.gxi-tag.gxi-tone-positive::before{background:var(--gcc-semantic-positive)}'
assert s.count(anchor)==1,('pill anchor',s.count(anchor))
rep(anchor,anchor+css.replace(chr(10),' '),'pill css')
rep('Unified 10.44 / Hub density','Unified 10.45 / Phase 6 slice 1','label')
OUT.write_text(s,encoding='utf-8',newline='\n')
print('Wrote',OUT,OUT.stat().st_size,hashlib.sha256(OUT.read_bytes()).hexdigest())
