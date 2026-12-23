from pathlib import Path
import json
import subprocess

ROOT = Path('.')
BASE = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.25.html'
OUT = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.26.html'
DESIGN = ROOT / 'design' / 'stitch' / 'playing-xi.html'

s = BASE.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


# Tailwind: reuse Screen 05's design tokens, scanning the sheet renderer for classes.
design = DESIGN.read_text(encoding='utf-8')
cfg = design.split('id="tailwind-config">')[1].split('</script>')[0]
cfg += "\nmodule.exports.content=['./src/adapters/playingXiSheet1026.js'];\n"
(ROOT / '.cache').mkdir(exist_ok=True)
(ROOT / '.cache' / 'playingxi.cjs').write_text(cfg, encoding='utf-8', newline='\n')
css = subprocess.check_output([
    'node', 'node_modules/tailwindcss/lib/cli.js',
    '-c', '.cache/playingxi.cjs',
    '-i', 'src/styles/base.css',
    '--minify',
]).decode('utf-8')
css += (ROOT / 'src' / 'styles' / 'playingXi1026.css').read_text(encoding='utf-8')

adapter = (ROOT / 'src' / 'adapters' / 'playingXi1026.js').read_text(encoding='utf-8')
sheet = (ROOT / 'src' / 'adapters' / 'playingXiSheet1026.js').read_text(encoding='utf-8')
mount = (ROOT / 'src' / 'adapters' / 'playingXiMount1026.js').read_text(encoding='utf-8')

bundle = '\n'.join([
    'window.playingXiCSS=' + json.dumps(css) + ';',
    adapter,
    sheet,
    mount,
])
bundle = bundle.replace('</script', '<\\/script')

# Replace the v10.25 sheet bundle (last script before </body>) with the polished one.
start = s.index('<script>window.playingXiCSS=')
end = s.index('</script></body>', start)
s = s[:start] + '<script>' + bundle + s[end:]

# Dialog nits in the legacy metric dialog: label/value spacing and a bar-colour legend
# (bands in Va(): gold >= 90, green >= 80, paper >= 65, muted below).
rep('children:"Overall Rating"', 'children:"Overall Rating "')
rep(
    ',(c.primary||[]).map((u,h)=>a.jsx(Ra,{label:u.label,value:u.value},h))',
    ',a.jsx("p",{className:l.muted,children:"Bar colour: gold 90+ \\u00b7 green 80+ \\u00b7 pale 65+ \\u00b7 grey below 65"}),'
    '(c.primary||[]).map((u,h)=>a.jsx(Ra,{label:u.label,value:u.value},h))',
)

# Toast sits at the top so it never overlaps a tall dialog's footer/Close button.
rep('#toast { position:fixed; inset:auto 16px 24px;', '#toast { position:fixed; inset:16px 16px auto;')

# Shell header at phone widths: let the club block take its own row instead of
# collapsing the club name to one letter beside Guides/Nav.
rep('</head>', '<style>@media (max-width:560px){'
    '._hudTopRow_16eew_15{flex-wrap:wrap}'
    '._hudClub_16eew_37{flex:1 1 100%;min-width:0}'
    '._hudClubName_16eew_48{overflow:visible;white-space:normal}'
    '._hudMeta_16eew_58{white-space:normal}'
    '}'
    # Very narrow phones: reclaim ~8px per side from the outer shell padding
    # so long surnames fit the name column on one line at 320px.
    '@media (max-width:359px){'
    '._shell_bg4by_16{box-sizing:border-box;padding-left:16px;padding-right:16px}'
    '}'
    '</style></head>')

rep('Unified 10.25 / Playing XI Sheet', 'Unified 10.26 / Playing XI Polish')

OUT.write_text(s, encoding='utf-8', newline='\n')
print(f'Wrote {OUT} ({OUT.stat().st_size} bytes)')
