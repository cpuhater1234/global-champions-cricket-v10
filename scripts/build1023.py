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
rep('''  function toast(text) {
    const el = $('toast');
    clearTimeout(el._hideTimer);
    el.classList.add('show');
    el.textContent = text;
    el._hideTimer = setTimeout(() => el.classList.remove('show'), 3500);
  }''', '''  let toastElement = null;
  // Browsers without Popover support reject ':popover-open', so check first.
  const toastIsOpen = el => !!el.showPopover && el.matches(':popover-open');
  function closeToastPopover(el) { if (toastIsOpen(el)) el.hidePopover(); }
  // Keep the toast inside the active modal (anything outside it is inert).
  function placeToast(el) {
    const open = [...document.querySelectorAll('dialog[open]')].filter(d => d.getClientRects().length);
    const host = open.find(d => d.contains(document.activeElement)) || open[open.length - 1] || document.body;
    if (el.parentNode !== host) { closeToastPopover(el); host.appendChild(el); }
    if (el.showPopover && !toastIsOpen(el)) el.showPopover();
  }
  function dismissToast(el) {
    window.clearTimeout(el._hideTimer);
    el._hostObserver?.disconnect();
    el.classList.remove('show');
    closeToastPopover(el);
    document.body.appendChild(el);
  }
  function toast(text) {
    const el = toastElement || (toastElement = $('toast'));
    window.clearTimeout(el._hideTimer);
    el._hostObserver?.disconnect();
    closeToastPopover(el);
    el.classList.add('show');
    placeToast(el);
    el.textContent = text;
    el._hostObserver = new window.MutationObserver(() => placeToast(el));
    el._hostObserver.observe(document.body, {childList:true, subtree:true, attributes:true, attributeFilter:['open']});
    el._hideTimer = window.setTimeout(() => dismissToast(el), 3500);
  }''')
rep('''    const t = $('toast');
    clearTimeout(t._hideTimer);
    t.classList.remove('show');''', '''    dismissToast(toastElement || (toastElement = $('toast')));''')
rep('Unified 10.22 / Toast Live Region', 'Unified 10.23 / Visible Toasts')
P('releases/playable/GCC-Unified-10.23.html').write_text(s, encoding='utf-8', newline='\n')
