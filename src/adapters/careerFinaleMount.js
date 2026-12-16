(function () {
  function mountCareerFinale(container, options = {}) {
    if (!container) {
      throw new Error('mountCareerFinale requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCCareerFinale : null;
    if (!api) {
      throw new Error('window.GCCCareerFinale must be loaded before mountCareerFinale');
    }

    const onNavigate = options.onNavigate || ((route) => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        const map = { archive: 'archive', home: 'home', finish: 'finishCareer' };
        if (map[route]) window.GCC8.dispatch(map[route]);
      }
    });

    function render() {
      const vm = api.buildCareerLegacyViewModel(options.state);
      if (container.dataset) {
        container.dataset.managerScore = String(vm.verdict.managerScore);
        container.dataset.tierBand = vm.verdict.tierBand;
        container.dataset.canFinishCareer = String(vm.canFinishCareer);
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderCareerFinale === 'function') {
        window.renderCareerFinale(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchCareerLegacyAction(action, options.engine);

      if (action.type === 'OPEN_ARCHIVE') {
        onNavigate('archive');
        return result;
      }
      if (action.type === 'RETURN_HOME') {
        onNavigate('home');
        return result;
      }
      if (action.type === 'FINISH_CAREER') {
        onNavigate('finish');
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildCareerLegacyViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCCareerFinale) {
      window.GCCCareerFinale.mountCareerFinale = mountCareerFinale;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCCareerFinale = window.GCCCareerFinale || {};
    window.GCCCareerFinale.mountCareerFinale = mountCareerFinale;
  }
})();
