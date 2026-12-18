(function () {
  function mountTradePreMatch(container, options = {}) {
    if (!container) {
      throw new Error('mountTradePreMatch requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCTradePreMatch : null;
    if (!api) {
      throw new Error('window.GCCTradePreMatch must be loaded before mountTradePreMatch');
    }

    const onClose = options.onClose || (() => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('closeModal');
      }
    });

    function render() {
      const vm = api.buildTradePreMatchViewModel(options.state);
      if (container.dataset) {
        container.dataset.modalMode = vm.mode;
        if (vm.trade) {
          container.dataset.canReviewOffer = String(vm.trade.evaluation.canReviewOffer);
        }
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderTradePreMatch === 'function') {
        window.renderTradePreMatch(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchTradePreMatchAction(action, options.engine);

      if (action.type === 'CLOSE_MODAL' || action.type === 'CANCEL_TRADE') {
        onClose();
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildTradePreMatchViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCTradePreMatch) {
      window.GCCTradePreMatch.mountTradePreMatch = mountTradePreMatch;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCTradePreMatch = window.GCCTradePreMatch || {};
    window.GCCTradePreMatch.mountTradePreMatch = mountTradePreMatch;
  }
})();
