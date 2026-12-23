from pathlib import Path
import json, subprocess, hashlib
ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.28.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.29.html'
DESIGN = ROOT / 'design/stitch/playing-xi.html'
s = BASE.read_text(encoding='utf-8')

def rep(a, b, label=''):
    global s
    assert s.count(a) == 1, (label or a[:80], s.count(a))
    s = s.replace(a, b)

def src(p):
    return (ROOT / p).read_text(encoding='utf-8')

# F: delete the dead duplicate standalone Playing XI adapter + old mount
# (build108 block) from the 10.29 copy only. One GCCPlayingXI remains.
rep(src('src/adapters/playingXi.js'), '', 'old playingXi.js block')
rep(src('src/adapters/playingXiMount.js'), '', 'old playingXiMount.js block')

# B: route bridge 1029 swapped into the 10.29 copy only; the old IIFE is
# the unique anchor and the build fails if it is missing or not unique.
rep(src('src/adapters/routeBridge.js'), src('src/adapters/routeBridge1029.js'), 'routeBridge IIFE anchor')

# C: Season Hub 1029 swapped into the 10.29 copy only.
rep(src('src/adapters/seasonHub.js'), src('src/adapters/seasonHub1029.js'), 'seasonHub block')

# A: auto-pick through the same named dispatch as every other XI action.
# No bind('autoPick') existed; add it beside naturalOrder in the 10.29 copy.
rep("bind('naturalOrder',['team'],()=>{assert(!s.pendingSwapIn,'Finish or cancel your swap first.');G.autoOrderXI();});",
    "bind('naturalOrder',['team'],()=>{assert(!s.pendingSwapIn,'Finish or cancel your swap first.');G.autoOrderXI();});\n bind('autoPick',['team'],()=>{assert(!s.pendingSwapIn,'Finish or cancel your swap first.');G.selectRecommendedXI();});",
    'naturalOrder bind anchor')

# Playing XI 1029 bundle (Tailwind scans the three 1029 sources only).
design = DESIGN.read_text(encoding='utf-8')
cfg = design.split('id="tailwind-config">')[1].split('</script>')[0]
cfg += "\nmodule.exports.content=['./src/adapters/playingXi1029.js','./src/adapters/playingXiSheet1029.js','./src/adapters/playingXiMount1029.js'];\n"
(ROOT / '.cache').mkdir(exist_ok=True)
(ROOT / '.cache/playingxi.cjs').write_text(cfg, encoding='utf-8', newline='\n')
css = subprocess.check_output(['node', 'node_modules/tailwindcss/lib/cli.js', '-c', '.cache/playingxi.cjs', '-i', 'src/styles/base.css', '--minify']).decode()
tokens = src('src/styles/tokens.css')
css = tokens + css + src('src/styles/playingXi1029.css')
bundle = '\n'.join([
    'window.playingXiCSS=' + json.dumps(css) + ';',
    src('src/adapters/playingXi1029.js'),
    src('src/adapters/playingXiSheet1029.js'),
    src('src/adapters/playingXiMount1029.js'),
]).replace('</script', '<\\/script')
start = s.index('<script>window.playingXiCSS=')
end = s.index('</script></body>', start)
s = s[:start] + '<script>' + bundle + s[end:]

rep('Unified 10.28 / Design Foundations', 'Unified 10.29 / Stabilisation')
OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
