from pathlib import Path as P

w = P('.')
base_path = w / 'releases' / 'playable' / 'GCC-Unified-10.16.html'
out_path = w / 'releases' / 'playable' / 'GCC-Unified-10.17.html'

s = base_path.read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


adapter_js = (w / 'src' / 'adapters' / 'earlyScreens.js').read_text(encoding='utf-8')

rep(
    '</head>',
    '<script>' + adapter_js + '</script></head>',
)

if 'Unified 10.16 / Confirmations & Guides' in s:
    rep('Unified 10.16 / Confirmations & Guides', 'Unified 10.17 / Early Screens (Final)')

out_path.write_text(s, encoding='utf-8')
