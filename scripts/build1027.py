from pathlib import Path
import json, subprocess, hashlib
ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.26.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.27.html'
DESIGN = ROOT / 'design/stitch/playing-xi.html'
s = BASE.read_text(encoding='utf-8')
def rep(a,b):
    global s
    assert s.count(a)==1, (a[:80], s.count(a))
    s=s.replace(a,b)
design = DESIGN.read_text(encoding='utf-8')
cfg = design.split('id="tailwind-config">')[1].split('</script>')[0]
cfg += "\nmodule.exports.content=['./src/adapters/playingXiSheet1027.js'];\n"
(ROOT/'.cache').mkdir(exist_ok=True)
(ROOT/'.cache/playingxi.cjs').write_text(cfg, encoding='utf-8', newline='\n')
css = subprocess.check_output(['node','node_modules/tailwindcss/lib/cli.js','-c','.cache/playingxi.cjs','-i','src/styles/base.css','--minify']).decode()
css += (ROOT/'src/styles/playingXi1027.css').read_text(encoding='utf-8')
bundle = '\n'.join([
    'window.playingXiCSS=' + json.dumps(css) + ';',
    (ROOT/'src/adapters/playingXi1027.js').read_text(encoding='utf-8'),
    (ROOT/'src/adapters/playingXiSheet1027.js').read_text(encoding='utf-8'),
    (ROOT/'src/adapters/playingXiMount1026.js').read_text(encoding='utf-8'),
]).replace('</script','<\\/script')
start = s.index('<script>window.playingXiCSS='); end = s.index('</script></body>', start)
s = s[:start] + '<script>' + bundle + s[end:]
rep("s.fullSchedule.length?(s.round===14?'Season complete':'Round '+(s.round+1)):s.year===2008?'Foundation':'Preseason')",
    "s.finals&&s.finals.stage==='done'?'Season complete':s.fullSchedule.length?(s.round>=14?'Regular season complete':'Round '+(s.round+1)):s.year===2008?'Foundation':'Preseason')")
rep('a.jsx(st,{abbr:n.abbr,name:n.name,colour:n.c,size:32})','a.jsx(st,{abbr:n.abbr,name:n.name,colour:n.colour||n.c,size:32})')
rep('style:n?.c?{"--club":n.c,"--club-ink":Wn(n.c)}:void 0','style:(n?.colour||n?.c)?{"--club":n.colour||n.c,"--club-ink":Wn(n.colour||n.c)}:void 0')
# Team analysis only, and only over the team sheet. Score-band bar colours are untouched.
D = 'body:has(#gcc-playing-xi) dialog:has(._track_11k1g_45)'
dialog = ''.join(f'{D}{sel}{{{body}}}' for sel, body in [
    ('', 'background:#0f1c2e;border-color:#3a4f66;border-top-color:#3ec6e0;color:#e8eef8'),
    (' ._head_1xq57_42', 'border-bottom-color:#3a4f66'),
    (' ._eyebrow_1xq57_84', 'color:#7ad7e8'),
    (' ._headerIcon_188f9_69', 'color:#7ad7e8'),
    (' ._head_1xq57_42 svg', 'color:#7ad7e8'),
    (' ._headMain_1xq57_51>:first-child', 'color:#7ad7e8;border-color:#3a4f66;background:#162338'),
    (' ._panel_188f9_2', 'background:#162338;border-color:#3a4f66;color:#e8eef8'),
    (' ._header_188f9_47', 'background:#0b1524;border-bottom-color:#3a4f66;color:#7ad7e8'),
    (' ._track_11k1g_45', 'background:#0b1524;border-color:#3a4f66'),
    (' ._footer_1xq57_123', 'background:#0b1524;border-top-color:#3a4f66'),
    (' ._footer_1xq57_123 button', 'background:#162338;border-color:#3ec6e0;color:#e8eef8'),
    (' ._close_1xq57_103', 'background:#162338;border-color:#3a4f66;color:#e8eef8'),
])
rep('</head>', '<style>' + dialog + '</style></head>') if s.count('</head>') == 1 else rep('<script>window.playingXiCSS=', '<style>' + dialog + '</style><script>window.playingXiCSS=')
rep('Unified 10.26 / Playing XI Polish','Unified 10.27 / Playing XI Broadcast')
OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
