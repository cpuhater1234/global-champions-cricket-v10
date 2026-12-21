from pathlib import Path as P
import json
import zipfile

w = P('.')
base_path = w / 'releases' / 'playable' / 'GCC-Unified-10.6.html'
out_path = w / 'releases' / 'playable' / 'GCC-Unified-10.7.html'

s = base_path.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


stitch_html = ''
stitch_file = w / 'design' / 'stitch' / 'draft.html'
zip_file = w / 'design' / 'stitch' / 'stitch_cricket_game_design_system (13).zip'

if stitch_file.exists():
    stitch_html = stitch_file.read_text(encoding='utf-8')
elif zip_file.exists():
    with zipfile.ZipFile(zip_file, 'r') as zf:
        candidates = [
            n for n in zf.namelist()
            if n.lower().endswith('.html') and ('draft' in n.lower() or '04.' in n.lower())
        ]
        if candidates:
            stitch_html = zf.read(candidates[0]).decode('utf-8', errors='replace')

adapter_js = (w / 'src' / 'adapters' / 'draft.js').read_text(encoding='utf-8')
mount_js = (w / 'src' / 'adapters' / 'draftMount.js').read_text(encoding='utf-8')

stitch_script = ''
if stitch_html:
    stitch_script = 'window.gccDraftTemplate=' + json.dumps(stitch_html).replace('</', '<\\/') + ';'

rep(
    '</head>',
    '<script>' + stitch_script + adapter_js + mount_js + '</script></head>',
)

if 'Unified 10.6 / Offseason' in s:
    rep('Unified 10.6 / Offseason', 'Unified 10.7 / Draft Room')

out_path.write_text(s, encoding='utf-8', newline='\n')
