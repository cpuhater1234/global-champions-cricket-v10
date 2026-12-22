from pathlib import Path as P

s = P('releases/playable/GCC-Unified-10.21.html').read_text(encoding='utf-8')

def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)

rep(
    '<div id="toast" class="toast"></div>',
    '<div id="toast" class="toast" role="status" aria-live="polite"></div>',
)

rep(
    "el.textContent = text;\n    el.classList.add('show');",
    "el.classList.add('show');\n    el.textContent = text;",
)

rep(
    "el._hideTimer = setTimeout(() => el.classList.remove('show'), 900);",
    "el._hideTimer = setTimeout(() => el.classList.remove('show'), 3500);",
)

rep('Unified 10.21 / Load Error Announcement', 'Unified 10.22 / Toast Live Region')

P('releases/playable/GCC-Unified-10.22.html').write_text(s, encoding='utf-8', newline='\n')