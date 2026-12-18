from pathlib import Path as P
import json
import zipfile

w = P('.')
base_path = w / 'releases' / 'playable' / 'GCC-Unified-10.16.html'
out_path = w / 'releases' / 'playable' / 'GCC-Unified-10.17.html'

s = base_path.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


adapter_js = (w / 'src' / 'adapters' / 'earlyScreens.js').read_text(encoding='utf-8')
route_js = (w / 'src' / 'adapters' / 'routeBridge.js').read_text(encoding='utf-8')

stitch_html = ''
stitch_file = w / 'design' / 'stitch' / 'finals.html'
zip_file = w / 'design' / 'stitch' / 'stitch_cricket_game_design_system (13).zip'

if stitch_file.exists():
    stitch_html = stitch_file.read_text(encoding='utf-8', errors='replace')
elif zip_file.exists():
    with zipfile.ZipFile(zip_file, 'r') as zf:
        candidates = [
            n for n in zf.namelist()
            if n.lower().endswith('.html') and ('early' in n.lower() or 'title' in n.lower() or 'club' in n.lower() or '17.' in n.lower() or 'final' in n.lower())
        ]
        if candidates:
            stitch_html = zf.read(candidates[0]).decode('utf-8', errors='replace')

stitch_script = ''
if stitch_html:
    stitch_script = 'window.gccEarlyScreensTemplate=' + json.dumps(stitch_html).replace('</', '<\\/') + ';'

rep(
    '</head>',
    '<script>' + stitch_script + adapter_js + route_js + '</script></head>',
)

if 'Unified 10.16 / Confirmations & Guides' in s:
    rep('Unified 10.16 / Confirmations & Guides', 'Unified 10.17 / Early Screens (Final)')

out_path.write_text(s, encoding='utf-8', newline='\n')
