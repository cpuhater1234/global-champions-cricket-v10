(function () {
  function mountFullScorecard(container, options = {}) {
    if (!container) {
      throw new Error('mountFullScorecard requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCFullScorecardAdapter : null;
    if (!api) {
      throw new Error('window.GCCFullScorecardAdapter must be loaded before mountFullScorecard');
    }

    const onClose = options.onClose || (() => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('closeModal');
      }
    });

    function render() {
      const vm = api.buildFullScorecardViewModel(options.state);
      if (container.dataset) {
        container.dataset.matchId = vm.matchId;
        container.dataset.activeInnings = String(vm.activeInningsNumber);
        container.dataset.displayOnly = String(vm.displayOnly);
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderFullScorecard === 'function') {
        window.renderFullScorecard(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchFullScorecardAction(action, options.engine);

      if (action.type === 'CLOSE_SCORECARD') {
        onClose();
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildFullScorecardViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCFullScorecardAdapter) {
      window.GCCFullScorecardAdapter.mountFullScorecard = mountFullScorecard;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCFullScorecardAdapter = window.GCCFullScorecardAdapter || {};
    window.GCCFullScorecardAdapter.mountFullScorecard = mountFullScorecard;
  }
})();
