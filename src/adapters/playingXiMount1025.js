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
    let dialogWatcher = null;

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

    function stopDialogWatcher() {
      if (dialogWatcher) {
        clearInterval(dialogWatcher);
        dialogWatcher = null;
      }
    }

    function restoreDialogFocus() {
      const key = dialogOpenerKey;
      const fallback = dialogFallbackKey;
      dialogOpenerKey = null;
      dialogFallbackKey = null;
      dialogWasOpen = false;
      stopDialogWatcher();
      if (key || fallback) restoreFocus({ hadFocus: true, key }, fallback);
    }

    // Dialogs live outside the shadow root and closing one does not
    // refresh the sheet, so watch for the modal to close and then put
    // keyboard focus back on the control that opened it.
    function watchDialogClose() {
      stopDialogWatcher();
      if (typeof window === 'undefined' || !window.GCC8) return;
      let ticks = 0;
      dialogWatcher = setInterval(() => {
        ticks += 1;
        const modalOpen = window.GCC8?.ui?.modal != null;
        if (modalOpen) {
          dialogWasOpen = true;
        } else if (dialogWasOpen) {
          restoreDialogFocus();
        } else if (ticks > 50) {
          // The dialog never opened; do not steal focus later.
          dialogOpenerKey = null;
          dialogFallbackKey = null;
          stopDialogWatcher();
        }
      }, 100);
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

    if (typeof window !== 'undefined' && window.GCCPlayingXI) {
      window.GCCPlayingXI.mountPlayingXI = mountPlayingXI;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCPlayingXI = window.GCCPlayingXI || {};
    window.GCCPlayingXI.mountPlayingXI = mountPlayingXI;
  }
})();
