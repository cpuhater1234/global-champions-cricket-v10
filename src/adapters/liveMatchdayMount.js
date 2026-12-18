(function () {
  function mountLiveMatchday(container, options = {}) {
    if (!container) {
      throw new Error('mountLiveMatchday requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCLiveMatchday : null;
    if (!api) {
      throw new Error('window.GCCLiveMatchday must be loaded before mountLiveMatchday');
    }

    const onViewResult = options.onViewResult || ((matchId) => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('matchResult', [matchId]);
      }
    });

    function render() {
      const vm = api.buildLiveMatchdayViewModel(options.state);
      if (container.dataset) {
        container.dataset.matchStage = vm.stage;
        container.dataset.powerplayStatus = vm.powerplay.status;
        container.dataset.pendingBowler = String(vm.pendingBowlerSelection);
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderLiveMatchday === 'function') {
        window.renderLiveMatchday(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const prevVm = api.buildLiveMatchdayViewModel(options.state);
      const result = api.dispatchLiveMatchdayAction(action, options.engine);

      if (action.type === 'VIEW_MATCH_RESULT') {
        onViewResult(prevVm.matchId);
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildLiveMatchdayViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCLiveMatchday) {
      window.GCCLiveMatchday.mountLiveMatchday = mountLiveMatchday;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCLiveMatchday = window.GCCLiveMatchday || {};
    window.GCCLiveMatchday.mountLiveMatchday = mountLiveMatchday;
  }
})();
