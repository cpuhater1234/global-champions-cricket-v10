/* v10.40 QA shell: skip link + heading guarantee, global error surface,
   save-size warning. Presentation only: reads no engine state, writes no
   save data, invents no statistics. */
(() => {
  const SAVE_KEY = 'gcc-save-v10';
  const SAVE_WARN_CHARS = 3000000; // localStorage quotas sit near 5M chars
  let saveWarned = false;

  function banner(kind, text, role) {
    document.querySelector(`.gcc1040-banner[data-kind="${kind}"]`)?.remove();
    const el = document.createElement('div');
    el.className = 'gcc1040-banner';
    el.dataset.kind = kind;
    el.setAttribute('role', role);
    const msg = document.createElement('span');
    msg.textContent = text;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = kind === 'error' ? 'Reload' : 'Dismiss';
    btn.addEventListener('click', () => {
      if (kind === 'error') location.reload();
      else el.remove();
    });
    el.append(msg, btn);
    document.body.append(el);
    return el;
  }

  function showError() {
    banner('error',
      'Something went wrong on this screen. Your saved career has not been changed by this message — reload to continue.',
      'alert');
  }

  async function checkSaveSize() {
    if (saveWarned) return false;
    let chars = 0;
    try { chars = (localStorage.getItem(SAVE_KEY) || '').length; } catch { /* storage unavailable */ }
    let nearQuota = chars > SAVE_WARN_CHARS;
    if (!nearQuota && navigator.storage?.estimate) {
      try {
        const { usage, quota } = await navigator.storage.estimate();
        nearQuota = quota > 0 && usage / quota > 0.8;
      } catch { /* estimate unavailable */ }
    }
    if (!nearQuota) return false;
    saveWarned = true;
    banner('save',
      'Your saved career is getting large for this browser\'s storage. It still saves, but finishing older seasons keeps it healthy.',
      'status');
    return true;
  }

  function ensureLandmarks() {
    if (!document.querySelector('.gcc1040-skip')) {
      const skip = document.createElement('a');
      skip.className = 'gcc1040-skip';
      skip.href = '#gcc-main';
      skip.textContent = 'Skip to main content';
      document.body.prepend(skip);
    }
    const main = document.querySelector('main') || document.querySelector('h1')?.parentElement;
    if (main && !document.getElementById('gcc-main')) {
      main.id = 'gcc-main';
      main.tabIndex = -1;
    }
    const ours = document.querySelector('h1.gcc1040-sr-only');
    if (!document.querySelector('h1:not(.gcc1040-sr-only)')) {
      if (!ours) {
        const h1 = document.createElement('h1');
        h1.className = 'gcc1040-sr-only';
        h1.textContent = 'Global Champions Cricket';
        document.body.prepend(h1);
      }
    } else if (ours) {
      ours.remove();
    }
  }

  window.addEventListener('error', showError);
  window.addEventListener('unhandledrejection', showError);
  window.GCC_QA1040 = { showError, checkSaveSize, ensureLandmarks };

  const start = () => {
    ensureLandmarks();
    checkSaveSize();
    let queued = false;
    new MutationObserver(() => {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; ensureLandmarks(); });
    }).observe(document.body, { childList: true, subtree: true });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
