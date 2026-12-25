from pathlib import Path
import json, subprocess, hashlib
ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.27.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.28.html'
DESIGN = ROOT / 'design/stitch/playing-xi.html'
s = BASE.read_text(encoding='utf-8')
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)
design = DESIGN.read_text(encoding='utf-8')
cfg = design.split('id="tailwind-config">')[1].split('</script>')[0]
# Scan every adapter source the bundle ships, so a class used only in the
# mount/adapter cannot silently vanish (the xl:hidden incident).
cfg += "\nmodule.exports.content=['./src/adapters/playingXi1028.js','./src/adapters/playingXiSheet1028.js','./src/adapters/playingXiMount1028.js'];\n"
(ROOT / '.cache').mkdir(exist_ok=True)
(ROOT / '.cache/playingxi.cjs').write_text(cfg, encoding='utf-8', newline='\n')
css = subprocess.check_output(['node', 'node_modules/tailwindcss/lib/cli.js', '-c', '.cache/playingxi.cjs', '-i', 'src/styles/base.css', '--minify']).decode()
tokens = (ROOT / 'src/styles/tokens.css').read_text(encoding='utf-8')
css = tokens + css + (ROOT / 'src/styles/playingXi1028.css').read_text(encoding='utf-8')
bundle = '\n'.join([
    'window.playingXiCSS=' + json.dumps(css) + ';',
    (ROOT / 'src/adapters/playingXi1028.js').read_text(encoding='utf-8'),
    (ROOT / 'src/adapters/playingXiSheet1028.js').read_text(encoding='utf-8'),
    (ROOT / 'src/adapters/playingXiMount1028.js').read_text(encoding='utf-8'),
]).replace('</script', '<\\/script')
start = s.index('<script>window.playingXiCSS=')
end = s.index('</script></body>', start)
s = s[:start] + '<script>' + bundle + s[end:]

# Explicit dialog hook: the generic dialog component gains data-dialog from
# the dialog kind. Build fails loudly if either anchor moves.
rep('function Eu({open:e,title:t,eyebrow:r="",badgeIcon:n="",tone:i="default",footer:s=null,onClose:o,dismissable:d=!0,children:c})',
    'function Eu({open:e,title:t,eyebrow:r="",badgeIcon:n="",tone:i="default",footer:s=null,onClose:o,dismissable:d=!0,children:c,kind:k})')
rep('return a.jsxs("dialog",{ref:u,className:`${qe.dialog} ${h}`',
    'return a.jsxs("dialog",{ref:u,"data-dialog":k,className:`${qe.dialog} ${h}`')
rep('return a.jsx(Eu,{open:!!e,title:n||"Details",eyebrow:o.eyebrow,badgeIcon:o.badgeIcon,tone:o.tone,footer:d(),',
    'return a.jsx(Eu,{open:!!e,title:n||"Details",eyebrow:o.eyebrow,badgeIcon:o.badgeIcon,tone:o.tone,kind:i?.kind,footer:d(),')
assert 'data-dialog' in s

# Global tokens + shell harmonisation + Team analysis dialog, scoped by the
# explicit hook only. Interior hashed classes remain for panel/bar layout;
# the selector can no longer match player reports or other dialogs.
D = 'dialog[data-dialog="teamAnalysis"]'
dialog = ''.join(f'{D}{sel}{{{body}}}' for sel, body in [
    ('', 'background:var(--gcc-surface-base);border-color:var(--gcc-border);border-top-color:var(--gcc-accent);color:var(--gcc-text-primary)'),
    (' ._head_1xq57_42', 'border-bottom-color:var(--gcc-border)'),
    (' ._eyebrow_1xq57_84', 'color:var(--gcc-accent-soft)'),
    (' ._headerIcon_188f9_69', 'color:var(--gcc-accent-soft)'),
    (' ._head_1xq57_42 svg', 'color:var(--gcc-accent-soft)'),
    (' ._headMain_1xq57_51>:first-child', 'color:var(--gcc-accent-soft);border-color:var(--gcc-border);background:var(--gcc-surface-raised)'),
    (' ._panel_188f9_2', 'background:var(--gcc-surface-raised);border-color:var(--gcc-border);color:var(--gcc-text-primary)'),
    (' ._header_188f9_47', 'background:var(--gcc-surface-sunken);border-bottom-color:var(--gcc-border);color:var(--gcc-accent-soft)'),
    (' ._track_11k1g_45', 'background:var(--gcc-surface-sunken);border-color:var(--gcc-border)'),
    (' ._footer_1xq57_123', 'background:var(--gcc-surface-sunken);border-top-color:var(--gcc-border)'),
    (' ._footer_1xq57_123 button', 'background:var(--gcc-surface-raised);border-color:var(--gcc-accent);color:var(--gcc-text-primary)'),
    (' ._close_1xq57_103', 'background:var(--gcc-surface-raised);border-color:var(--gcc-border);color:var(--gcc-text-primary)'),
])
shell = (
    ':focus-visible{outline:3px solid var(--gcc-focus-ring-dark);outline-offset:2px;box-shadow:0 0 0 5px var(--gcc-focus-ring-light)}'
    '@media (prefers-reduced-motion: reduce){*,*::before,*::after{transition:none!important;animation:none!important}}'
)
style = '<style>' + tokens + shell + dialog + '</style>'
# Replace the v10.27 hashed-selector dialog style block if present.
import re
s, n = re.subn(r'<style>body:has\(#gcc-playing-xi\) dialog:has\([^<]*</style>', style, s, count=1)
assert n == 1, 'v10.27 dialog style block not found'
rep('Unified 10.27 / Playing XI Broadcast', 'Unified 10.28 / Design Foundations')
OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest())
