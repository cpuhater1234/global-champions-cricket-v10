from pathlib import Path as P

s = P('releases/playable/GCC-Unified-10.22.html').read_text(encoding='utf-8')

def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)

rep('  <div id="toast" class="toast" role="status" aria-live="polite"></div>', '')
rep('    <div id="root"></div>', '''    <div id="root"></div>
    <div id="toast" class="toast" popover="manual" role="status" aria-live="polite" aria-atomic="true"></div>''')
rep('</head>', '''<style>
#toast { position:fixed; inset:auto 16px 24px; margin:0 auto; width:fit-content;
  max-width:calc(100vw - 32px); box-sizing:border-box; padding:14px 20px;
  border:1px solid #4b655d; border-radius:8px; background:#142c25; color:#fff;
  box-shadow:0 8px 32px #0005; font:500 16px/1.4 Inter,system-ui,sans-serif;
  overflow-wrap:anywhere; z-index:2147483647; }
#toast:not(.show) { display:none; }
#toast.show { display:block; }
</style></head>''')
rep('  function toast(text) {', '  let toastElement = null;\n  function toast(text) {')
rep("    const el = $('toast');", "    const el = toastElement || (toastElement = $('toast'));")
rep("    const t = $('toast');", "    const t = toastElement || (toastElement = $('toast'));")
rep('''    clearTimeout(el._hideTimer);
    el.classList.add('show');
    el.textContent = text;
    el._hideTimer = setTimeout(() => el.classList.remove('show'), 3500);''', '''    window.clearTimeout(el._hideTimer);
    el._hostObserver?.disconnect();
    if (el.matches(':popover-open')) el.hidePopover();
    const dialog = [...document.querySelectorAll('dialog[open]')]
      .filter(d => d.getClientRects().length).at(-1);
    (dialog || document.body).appendChild(el);
    el.classList.add('show');
    if (el.showPopover) el.showPopover();
    el.textContent = text;
    el._hostObserver = new window.MutationObserver(() => {
      const host = el.closest('dialog');
      if (!el.isConnected || (host && !host.open)) {
        document.body.appendChild(el);
        if (el.showPopover && !el.matches(':popover-open')) el.showPopover();
      }
    });
    el._hostObserver.observe(document.body, {childList:true, subtree:true, attributes:true, attributeFilter:['open']});
    el._hideTimer = window.setTimeout(() => {
      el._hostObserver?.disconnect();
      el.classList.remove('show');
      if (el.matches(':popover-open')) el.hidePopover();
      document.body.appendChild(el);
    }, 3500);''')
rep('''    clearTimeout(t._hideTimer);
    t.classList.remove('show');''', '''    window.clearTimeout(t._hideTimer);
    t._hostObserver?.disconnect();
    t.classList.remove('show');
    if (t.matches(':popover-open')) t.hidePopover();
    document.body.appendChild(t);''')
rep('Unified 10.22 / Toast Live Region', 'Unified 10.23 / Visible Toasts')
P('releases/playable/GCC-Unified-10.23.html').write_text(s, encoding='utf-8', newline='\n')
