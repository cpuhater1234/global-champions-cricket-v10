(function () {
  function mountPlayerDossier(container, options = {}) {
    if (!container) {
      throw new Error('mountPlayerDossier requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCPlayerDossier : null;
    if (!api) {
      throw new Error('window.GCCPlayerDossier must be loaded before mountPlayerDossier');
    }

    const onClose = options.onClose || (() => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('closeModal');
      }
    });

    function render() {
      const vm = api.buildPlayerDossierViewModel(options.state);
      if (container.dataset) {
        container.dataset.dossierTab = vm.activeTab;
        container.dataset.playerId = String(vm.identity.playerId);
        container.dataset.hasManagement = String(Boolean(vm.management));
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderPlayerDossier === 'function') {
        window.renderPlayerDossier(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchPlayerDossierAction(action, options.engine);

      if (action.type === 'CLOSE_DOSSIER') {
        onClose();
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildPlayerDossierViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCPlayerDossier) {
      window.GCCPlayerDossier.mountPlayerDossier = mountPlayerDossier;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCPlayerDossier = window.GCCPlayerDossier || {};
    window.GCCPlayerDossier.mountPlayerDossier = mountPlayerDossier;
  }
})();
