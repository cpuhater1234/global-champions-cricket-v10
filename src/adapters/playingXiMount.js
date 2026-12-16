(function () {
  function mountPlayingXI(container, options = {}) {
    if (!container) {
      throw new Error('mountPlayingXI requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCPlayingXI : null;
    if (!api) {
      throw new Error('window.GCCPlayingXI must be loaded before mountPlayingXI');
    }

    const onReturn = options.onReturn || ((route) => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch(route === '@09' ? 'finals' : 'season');
      }
    });

    function render() {
      const vm = api.buildPlayingXIViewModel(options.state);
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
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchPlayingXIAction(action, options.engine);
      const nextVm = api.buildPlayingXIViewModel(options.state);

      if (action.type === 'CONFIRM_PLAYING_XI') {
        onReturn(nextVm.returnRoute);
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildPlayingXIViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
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
