/* v10.40 QA shell: skip link + heading guarantee, global error surface,
   save-size warning. Presentation only: reads no engine state, writes no
   save data, invents no statistics. */
(() => {
  const SAVE_KEY = 'gcc-save-v10';
  const SAVE_WARN_CHARS = 3000000; // localStorage quotas sit near 5M chars
  const SAVE_REWARN_GROWTH_CHARS = 500000;
  const SAVE_REWARN_RATIO_GROWTH = 0.05;
  const SAVE_CHECK_INTERVAL_MS = 60000;
  let saveWarnedAtChars = -1;
  let saveWarnedAtRatio = -1;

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
    let chars = 0;
    try { chars = (localStorage.getItem(SAVE_KEY) || '').length; } catch { /* storage unavailable */ }
    let ratio = -1;
    if (navigator.storage?.estimate) {
      try {
        const { usage, quota } = await navigator.storage.estimate();
        if (quota > 0) ratio = usage / quota;
      } catch { /* estimate unavailable */ }
    }
    const nearQuota = chars > SAVE_WARN_CHARS || ratio > 0.8;
    if (!nearQuota) return false;
    // Never cover the error banner's Reload action: both banners are
    // fixed to the same corner, so defer the save warning until the
    // error is gone (the periodic re-check will raise it then).
    if (document.querySelector('.gcc1040-banner[data-kind="error"]')) return false;
    if (document.querySelector('.gcc1040-banner[data-kind="save"]')) return false;
    // Warn once, then again only if the save keeps growing materially
    // during the session: dismissing must not silence a save that is
    // still swelling toward the quota, and a steady save must not nag
    // on every periodic re-check.
    const firstWarning = saveWarnedAtChars < 0;
    // An unavailable estimate is ratio -1, not a baseline: comparing a
    // later real ratio against -1 would re-warn with no material
    // growth. Ratio growth only counts from a recorded real ratio.
    const grewMaterially = chars >= saveWarnedAtChars + SAVE_REWARN_GROWTH_CHARS
      || (saveWarnedAtRatio >= 0 && ratio > 0.8
        && ratio >= saveWarnedAtRatio + SAVE_REWARN_RATIO_GROWTH);
    if (!firstWarning && !grewMaterially) {
      // Establish the ratio baseline silently once an estimate exists,
      // so future growth is measured from reality, not from -1.
      if (saveWarnedAtRatio < 0 && ratio >= 0) saveWarnedAtRatio = ratio;
      return false;
    }
    saveWarnedAtChars = chars;
    if (ratio >= 0) saveWarnedAtRatio = ratio;
    banner('save',
      'Your saved career is getting large for this browser\'s storage. It still saves, but finishing older seasons keeps it healthy.',
      'status');
    return true;
  }

  function isVisible(el) {
    if (!el?.isConnected) return false;
    for (let node = el; node && node !== document.body; node = node.parentElement) {
      if (node.hidden || node.inert || node.getAttribute?.('aria-hidden') === 'true') return false;
    }
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function visibleMainTarget() {
    // Several screens live in the DOM at once and hidden ones stay
    // mounted, so the first <main> is often a hidden screen. The skip
    // link must land on the main region the player can actually see:
    // the largest visible main, else the visible heading itself.
    const mains = [...document.querySelectorAll('main, [role="main"]')]
      .filter(isVisible)
      .sort((a, b) => {
        const ra = a.getBoundingClientRect();
        const rb = b.getBoundingClientRect();
        return rb.width * rb.height - ra.width * ra.height;
      });
    if (mains.length) return mains[0];
    return [...document.querySelectorAll('h1:not(.gcc1040-sr-only)')].find(isVisible) || null;
  }

  function ensureLandmarks() {
    let skip = document.querySelector('.gcc1040-skip');
    if (!skip) {
      skip = document.createElement('a');
      skip.className = 'gcc1040-skip';
      skip.textContent = 'Skip to main content';
      skip.addEventListener('click', (event) => {
        const target = visibleMainTarget();
        if (!target) return;
        event.preventDefault();
        ensureLandmarks();
        target.tabIndex = -1;
        target.focus({ preventScroll: true });
        target.scrollIntoView();
      });
      document.body.prepend(skip);
    }
    const target = visibleMainTarget();
    if (target) {
      // Never overwrite a screen's own id (dynastyMain, g8stage, ...):
      // point the skip link at whatever id the visible main already
      // has, and only mint #gcc-main for a main with no id.
      if (!target.id) target.id = 'gcc-main';
      if (!target.hasAttribute('tabindex')) target.tabIndex = -1;
      if (target.dataset.gcc1040Target !== '1') target.dataset.gcc1040Target = '1';
      const href = `#${target.id}`;
      if (skip.getAttribute('href') !== href) skip.href = href;
      // Clear stale markers from screens that have since hidden, so a
      // later screen change cannot resurrect a hidden skip target.
      document.querySelectorAll('[data-gcc1040-target]').forEach((el) => {
        if (el !== target) {
          delete el.dataset.gcc1040Target;
          if (el.id === 'gcc-main') el.removeAttribute('id');
        }
      });
    }
    const ours = document.querySelector('h1.gcc1040-sr-only');
    if (![...document.querySelectorAll('h1:not(.gcc1040-sr-only)')].some(isVisible)) {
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

  /* ==========================================================================
     DECISION NEEDED: xiProblem returns '' silently when infeasible — owner to decide whether to add a visible advisory under the primary action.
     Not fixed here: owner decision pending; this presentation-only adapter
     must not invent eligibility state or call the engine.
     ========================================================================== */
  window.addEventListener('error', showError);
  window.addEventListener('unhandledrejection', showError);
  window.GCC_QA1040 = { showError, checkSaveSize, ensureLandmarks };

  const start = () => {
    ensureLandmarks();
    checkSaveSize();
    // A career save grows during a session (seasons, archive, ledger),
    // so a startup-only check misses the moment it nears the quota.
    setInterval(checkSaveSize, SAVE_CHECK_INTERVAL_MS);
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') checkSaveSize();
    });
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
