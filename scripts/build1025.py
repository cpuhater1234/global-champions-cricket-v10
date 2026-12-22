from pathlib import Path
import json
import subprocess

ROOT = Path('.')
BASE = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.24.html'
OUT = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.25.html'
DESIGN = ROOT / 'design' / 'stitch' / 'playing-xi.html'

s = BASE.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


# Tailwind: reuse Screen 05's design tokens, scanning the sheet renderer for classes.
design = DESIGN.read_text(encoding='utf-8')
cfg = design.split('id="tailwind-config">')[1].split('</script>')[0]
cfg += "\nmodule.exports.content=['./src/adapters/playingXiSheet.js'];\n"
(ROOT / '.cache').mkdir(exist_ok=True)
(ROOT / '.cache' / 'playingxi.cjs').write_text(cfg, encoding='utf-8', newline='\n')
css = subprocess.check_output([
    'node', 'node_modules/tailwindcss/lib/cli.js',
    '-c', '.cache/playingxi.cjs',
    '-i', 'src/styles/base.css',
    '--minify',
]).decode('utf-8')
css += (ROOT / 'src' / 'styles' / 'playingXi.css').read_text(encoding='utf-8')

adapter = (ROOT / 'src' / 'adapters' / 'playingXi1025.js').read_text(encoding='utf-8')
sheet = (ROOT / 'src' / 'adapters' / 'playingXiSheet.js').read_text(encoding='utf-8')
mount = (ROOT / 'src' / 'adapters' / 'playingXiMount1025.js').read_text(encoding='utf-8')
host = (ROOT / 'src' / 'adapters' / 'playingXiHost.js').read_text(encoding='utf-8')

bundle = '\n'.join([
    'window.playingXiCSS=' + json.dumps(css) + ';',
    adapter,
    sheet,
    mount,
])
bundle = bundle.replace('</script', '<\\/script')

rep('</body>', '<script>' + bundle + '</script></body>')

start = s.index('function T0({props:e})')
end = s.index('function z0(', start)
s = s[:start] + host + s[end:]

rep('Unified 10.24 / Reduced Overs Copy', 'Unified 10.25 / Playing XI Sheet')

OUT.write_text(s, encoding='utf-8', newline='\n')
print(f'Wrote {OUT} ({OUT.stat().st_size} bytes)')
