from pathlib import Path as P
import json
import zipfile

w = P('.')
base_path = w / 'releases' / 'playable' / 'GCC-Unified-10.5.html'
out_path = w / 'releases' / 'playable' / 'GCC-Unified-10.6.html'

s = base_path.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


stitch_html = ''
stitch_file = w / 'design' / 'stitch' / 'offseason.html'
zip_file = w / 'design' / 'stitch' / 'stitch_cricket_game_design_system (13).zip'

if stitch_file.exists():
    stitch_html = stitch_file.read_text(encoding='utf-8')
elif zip_file.exists():
    with zipfile.ZipFile(zip_file, 'r') as zf:
        candidates = [
            n for n in zf.namelist()
            if n.lower().endswith('.html') and ('offseason' in n.lower() or '10.' in n.lower())
        ]
        if candidates:
            stitch_html = zf.read(candidates[0]).decode('utf-8', errors='replace')

adapter_js = (w / 'src' / 'adapters' / 'offseason.js').read_text(encoding='utf-8')
mount_js = (w / 'src' / 'adapters' / 'offseasonMount.js').read_text(encoding='utf-8')

stitch_script = ''
if stitch_html:
    stitch_script = 'window.gccOffseasonTemplate=' + json.dumps(stitch_html).replace('</', '<\\/') + ';'

rep(
    '</head>',
    '<script>' + stitch_script + adapter_js + mount_js + '</script></head>',
)

if 'Unified 10.5' in s:
    rep('Unified 10.5', 'Unified 10.6 / Offseason')

out_path.write_text(s, encoding='utf-8', newline='\n')
