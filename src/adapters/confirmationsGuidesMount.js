(function () {
  function mountConfirmationsGuides(container, options = {}) {
    if (!container) {
      throw new Error('mountConfirmationsGuides requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCConfirmationsGuides : null;
    if (!api) {
      throw new Error('window.GCCConfirmationsGuides must be loaded before mountConfirmationsGuides');
    }

    const onClose = options.onClose || (() => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('closeModal');
      }
    });

    function render() {
      const vm = api.buildConfirmationsGuidesViewModel(options.state);
      if (container.dataset) {
        container.dataset.dialogType = vm.dialogType;
        if (vm.handbook) {
          container.dataset.handbookSection = vm.handbook.activeSection;
        }
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderConfirmationsGuides === 'function') {
        window.renderConfirmationsGuides(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchConfirmationsGuidesAction(action, options.engine);

      if (action.type === 'CLOSE_MODAL' || action.type === 'CANCEL_DIALOG') {
        onClose();
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildConfirmationsGuidesViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCConfirmationsGuides) {
      window.GCCConfirmationsGuides.mountConfirmationsGuides = mountConfirmationsGuides;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCConfirmationsGuides = window.GCCConfirmationsGuides || {};
    window.GCCConfirmationsGuides.mountConfirmationsGuides = mountConfirmationsGuides;
  }
})();
