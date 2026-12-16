(function () {
  function mountMatchResult(container, options = {}) {
    if (!container) {
      throw new Error('mountMatchResult requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCMatchResult : null;
    if (!api) {
      throw new Error('window.GCCMatchResult must be loaded before mountMatchResult');
    }

    const onContinue = options.onContinue || ((route) => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        const map = { '@05': 'team', '@06': 'season', '@09': 'postSeason' };
        if (map[route]) window.GCC8.dispatch(map[route]);
      }
    });

    function render() {
      const vm = api.buildMatchResultViewModel(options.state);
      if (container.dataset) {
        container.dataset.continuationRoute = vm.continuationRoute;
        container.dataset.isNoResult = String(vm.isNoResult);
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderMatchResult === 'function') {
        window.renderMatchResult(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchMatchResultAction(action, options.engine);

      if (action.type === 'CONTINUE_SET_NEXT_XI') {
        onContinue('@05');
        return result;
      }
      if (action.type === 'CONTINUE_SEASON_HUB') {
        onContinue('@06');
        return result;
      }
      if (action.type === 'CONTINUE_BACK_TO_FINALS') {
        onContinue('@09');
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildMatchResultViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCMatchResult) {
      window.GCCMatchResult.mountMatchResult = mountMatchResult;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCMatchResult = window.GCCMatchResult || {};
    window.GCCMatchResult.mountMatchResult = mountMatchResult;
  }
})();
