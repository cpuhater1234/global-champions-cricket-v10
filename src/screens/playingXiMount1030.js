(function () {
  function mountPlayingXI(container, options = {}) {
    if (!container) {
      throw new Error('mountPlayingXI requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCPlayingXI : null;
    if (!api) {
      throw new Error('window.GCCPlayingXI must be loaded before mountPlayingXI');
    }

    const live = options.mode === 'live';
    const onReturn = options.onReturn || ((route) => {
      if (live) return;
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch(route === '@09' ? 'finals' : 'season');
      }
    });

    let lastVm = null;
    let pendingFallback = null;
    let clickHandler = null;
    let dialogOpenerKey = null;
    let dialogFallbackKey = null;
    let dialogWasOpen = false;
    let dialogCloseHandler = null;
    let dialogEls = [];
    let dialogObserver = null;
    let dialogRestoreTimers = [];
    let dialogTabHandler = null;
    let dialogUserTabbed = false;

    function scope() {
      if (options.shadowRoot) return options.shadowRoot;
      if (container.getRootNode) {
        const root = container.getRootNode();
        if (root && root.activeElement !== undefined) return root;
      }
      return typeof document !== 'undefined' ? document : null;
    }

    function captureFocus() {
      const root = scope();
      const active = root?.activeElement || null;
      const inside = Boolean(active && (active === container || container.contains?.(active)));
      return {
        hadFocus: inside,
        key: inside ? active.getAttribute?.('data-focus-key') : null,
      };
    }

    function focusKey(key) {
      if (!key || !container.querySelector) return false;
      const target = container.querySelector(`[data-focus-key="${String(key).replace(/["\\]/g, '')}"]`);
      if (!target || target.disabled) return false;
      target.focus?.({ preventScroll: true });
      return true;
    }

    function fallbackFor(action) {
      if (!action) return null;
      switch (action.type) {
        case 'ADD_TO_XI': return `xi-player-${action.playerId}`;
        case 'REMOVE_FROM_XI': return `bench-player-${action.playerId}`;
        case 'BEGIN_SWAP': return `replace-${lastVm?.xi?.[0]?.playerId ?? ''}`;
        case 'CANCEL_SWAP': return `bench-player-${lastVm?.pendingSwapIn?.playerId ?? ''}`;
        case 'REPLACE_XI': return `xi-player-${action.inPlayerId}`;
        case 'MOVE_BATTING_SLOT': return `move-${action.direction}-${action.playerId}`;
        case 'CLEAR_XI':
        case 'RESET_NATURAL_ORDER':
        case 'SELECT_RECOMMENDED_XI': return 'confirm-xi';
        default: return null;
      }
    }

    function restoreFocus(captured, fallbackKey) {
      if (!captured?.hadFocus) return;
      for (const key of [captured.key, fallbackKey]) {
        if (focusKey(key)) return;
      }
      const first = container.querySelector?.('[data-action]:not(:disabled)');
      if (first) first.focus?.({ preventScroll: true });
      else container.focus?.({ preventScroll: true });
    }

    function clearDialogRestoreTimers() {
      dialogRestoreTimers.forEach((id) => clearTimeout(id));
      dialogRestoreTimers = [];
      if (dialogTabHandler && typeof document !== 'undefined') {
        document.removeEventListener('keydown', dialogTabHandler, true);
        dialogTabHandler = null;
      }
    }

    function focusWasLost() {
      const root = scope();
      const active = root?.activeElement || null;
      const docActive = typeof document !== 'undefined' ? document.activeElement : null;
      const host = root?.host || null;
      // Focus on a control inside the sheet (or a nested shadow host) is not lost.
      // For a light-DOM mount scope() is the document, so body/documentElement
      // must be exempted here too or lost focus is mistaken for a user control
      // and the opener is never restored.
      const doc = typeof document !== 'undefined' ? document : null;
      if (active && active !== container && active !== host
        && active !== doc?.body && active !== doc?.documentElement) return false;
      // Focus on any control outside the sheet belongs to the user: light DOM
      // controls, another shadow root's control (docActive is that host), etc.
      if (docActive && docActive !== document.body && docActive !== document.documentElement
        && docActive !== container && docActive !== host) return false;
      // Only reclaim from body/document root/the sheet host/container itself.
      return true;
    }

    function stopDialogWatcher(keepRestoreTimers = false) {
      if (dialogCloseHandler) dialogEls.forEach((d) => d.removeEventListener?.('close', dialogCloseHandler));
      dialogEls = [];
      dialogCloseHandler = null;
      if (dialogObserver) { dialogObserver.disconnect(); dialogObserver = null; }
      if (!keepRestoreTimers) clearDialogRestoreTimers();
    }

    // Installed when the dialog opens, not when restoration is scheduled:
    // a fast Tab right after Escape can land before the observer/render
    // path schedules the restore retries, and a guard installed only then
    // would miss it and let a retry steal focus back to the opener.
    // Tabbing inside the open dialog is normal navigation and is ignored;
    // a Tab once no dialog is open is the user choosing their own target.
    function installDialogTabGuard() {
      if (dialogTabHandler || typeof document === 'undefined') return;
      dialogTabHandler = (event) => {
        if (event.key !== 'Tab') return;
        const modalOpen = Boolean(document.querySelector?.('dialog[open]'))
          || (typeof window !== 'undefined' && window.GCC8?.ui?.modal != null);
        if (modalOpen) return;
        dialogUserTabbed = true;
        clearDialogRestoreTimers();
      };
      document.addEventListener('keydown', dialogTabHandler, true);
    }

    function restoreDialogFocus() {
      const key = dialogOpenerKey;
      const fallback = dialogFallbackKey;
      dialogOpenerKey = null;
      dialogFallbackKey = null;
      dialogWasOpen = false;
      // A duplicate close notification (observer + close event + host render)
      // must not cancel the restoration timers already in flight.
      stopDialogWatcher(true);
      if (dialogUserTabbed) {
        // The user already Tabbed to their own target after close; never
        // reclaim focus from them.
        clearDialogRestoreTimers();
        return;
      }
      if (key || fallback) {
        installDialogTabGuard();
        // Host may refresh the sheet once more after close, replacing the
        // opener node; retry briefly until focus sticks.
        [0, 80, 200, 400].forEach((ms, index) => {
          const id = setTimeout(() => {
            if (index === 3) clearDialogRestoreTimers();
            if (!dialogUserTabbed && focusWasLost()) restoreFocus({ hadFocus: true, key }, fallback);
          }, ms);
          dialogRestoreTimers.push(id);
        });
      }
    }

    // Dialogs live outside the shadow root. Restore focus from the
    // dialog's own close event, scoped to the dialog this sheet opened;
    // no polling. The render() path below covers host refreshes.
    function watchDialogClose() {
      stopDialogWatcher();
      dialogUserTabbed = false;
      if (typeof document === 'undefined') return;
      installDialogTabGuard();
      // The host unmounts the dialog on close (no 'close' event), so watch
      // for the open dialog disappearing, scoped to this opener.
      let seenOpen = Boolean(document.querySelector('dialog[open]'));
      const check = () => {
        const open = Boolean(document.querySelector('dialog[open]'));
        if (open) { seenOpen = true; dialogWasOpen = true; return false; }
        if (seenOpen) { restoreDialogFocus(); return true; }
        return false;
      };
      if (typeof MutationObserver !== 'undefined' && document.body) {
        const mo = new MutationObserver(() => { if (check()) mo.disconnect(); });
        dialogObserver = mo;
        mo.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['open'] });
        setTimeout(() => mo.disconnect(), 30000);
      }
      const dlgs = [...document.querySelectorAll('dialog')];
      dialogEls = dlgs;
      dialogCloseHandler = () => { dialogWasOpen = true; setTimeout(restoreDialogFocus, 60); };
      dlgs.forEach((d) => d.addEventListener?.('close', dialogCloseHandler, { once: true }));
    }

    function render(fallbackKey) {
      const captured = captureFocus();
      const vm = api.buildPlayingXIViewModel(options.state);
      lastVm = vm;
      if (container.dataset) {
        container.dataset.xiContext = vm.context;
        container.dataset.xiCount = String(vm.eligibility.selectedCount);
        container.dataset.xiReturn = vm.returnRoute;
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderPlayingXI === 'function') {
        window.renderPlayingXI(container, vm, handleAction);
      }

      if (captured.hadFocus) {
        restoreFocus(captured, fallbackKey || pendingFallback);
      } else if (dialogOpenerKey) {
        // The host refreshes the sheet when a dialog opens and closes,
        // replacing the opener node. Once the dialog has closed, put
        // keyboard focus back on the control that opened it.
        const modalOpen = typeof window !== 'undefined' && window.GCC8?.ui?.modal != null;
        if (modalOpen) {
          dialogWasOpen = true;
        } else if (dialogWasOpen) {
          restoreDialogFocus();
        }
      }
      return vm;
    }

    function parseAction(el) {
      const type = el?.dataset?.action;
      if (!type) return null;
      let args = [];
      try { args = JSON.parse(el.dataset.args || '[]'); } catch { args = []; }
      if (!Array.isArray(args)) args = [];
      switch (type) {
        case 'MOVE_BATTING_SLOT':
          return { type, playerId: Number(args[0]), direction: args[1] === 'down' ? 'down' : 'up' };
        case 'REPLACE_XI':
          return { type, outPlayerId: Number(args[0]), inPlayerId: Number(args[1]) };
        case 'ADD_TO_XI':
        case 'REMOVE_FROM_XI':
        case 'BEGIN_SWAP':
        case 'OPEN_PLAYER_DOSSIER':
        case 'OPEN_INJURY_COVER':
          return { type, playerId: Number(args[0]) };
        default:
          return { type };
      }
    }

    function handleAction(action) {
      if (['OPEN_TEAM_ANALYSIS', 'OPEN_PLAYER_DOSSIER', 'OPEN_INJURY_COVER'].includes(action.type)) {
        dialogOpenerKey = captureFocus().key
          || (action.type === 'OPEN_TEAM_ANALYSIS' ? 'team-analysis'
            : action.type === 'OPEN_INJURY_COVER' ? `cover-${action.playerId}`
            : `xi-player-${action.playerId}`);
        dialogFallbackKey = action.type === 'OPEN_PLAYER_DOSSIER' ? `bench-player-${action.playerId}` : null;
        dialogWasOpen = false;
      }
      pendingFallback = fallbackFor(action);
      let result;
      try {
        result = api.dispatchPlayingXIAction(action, options.engine, options.mode);
      } catch (error) {
        pendingFallback = null;
        if (!live) throw error;
        render();
        return { ok: false, error: error?.message || 'The action could not be completed.' };
      }

      // Dialog-only actions leave the sheet untouched so the opener keeps
      // keyboard focus when the dialog closes.
      if (['OPEN_TEAM_ANALYSIS', 'OPEN_PLAYER_DOSSIER', 'OPEN_INJURY_COVER'].includes(action.type)) {
        pendingFallback = null;
        watchDialogClose();
        return result;
      }

      if (action.type === 'CONFIRM_PLAYING_XI') {
        pendingFallback = null;
        if (!live) {
          const nextVm = api.buildPlayingXIViewModel(options.state);
          onReturn(nextVm.returnRoute);
        }
        return result;
      }

      const fallback = pendingFallback;
      pendingFallback = null;
      render(fallback);
      return result;
    }

    function bindEvents() {
      if (clickHandler || typeof container.addEventListener !== 'function') return;
      clickHandler = (event) => {
        const target = event.target?.closest?.('[data-action]');
        if (!target || target.disabled || !container.contains?.(target)) return;
        const action = parseAction(target);
        if (!action) return;
        event.preventDefault();
        handleAction(action);
      };
      container.addEventListener('click', clickHandler);
    }

    bindEvents();
    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildPlayingXIViewModel(options.state),
      dispatch: handleAction,
      refresh: () => render(),
      render,
      update: () => render(),
      initialVm,
      destroy() {
        stopDialogWatcher();
        if (clickHandler && typeof container.removeEventListener === 'function') {
          container.removeEventListener('click', clickHandler);
          clickHandler = null;
        }
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
    };

    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCPlayingXI = window.GCCPlayingXI || {};
    window.GCCPlayingXI.mountPlayingXI = mountPlayingXI;
  }
})();
