from pathlib import Path as P

s = P('releases/playable/GCC-Unified-10.20.html').read_text(encoding='utf-8')

def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)

rep("el.id='gccLoadError';", "el.id='gccLoadError';el.setAttribute('role','alert');")
rep('Unified 10.20 / Slim & Harden', 'Unified 10.21 / Load Error Announcement')

P('releases/playable/GCC-Unified-10.21.html').write_text(s, encoding='utf-8', newline='\n')
