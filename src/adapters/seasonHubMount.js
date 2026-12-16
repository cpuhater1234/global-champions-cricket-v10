(function () {
  function mountSeasonHub(container, options = {}) {
    if (!container) {
      throw new Error('mountSeasonHub requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCSeasonHub : null;
    if (!api) {
      throw new Error('window.GCCSeasonHub must be loaded before mountSeasonHub');
    }

    const onNavigate = options.onNavigate || ((route, payload) => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        const map = { '@05': 'team', '@09': 'postSeason', '@10': 'review', '@11': 'trade' };
        if (map[route]) window.GCC8.dispatch(map[route], payload ? [payload] : []);
      }
    });

    function render() {
      const vm = api.buildSeasonHubViewModel(options.state);
      if (container.dataset) {
        container.dataset.seasonTab = vm.activeTab;
        container.dataset.seasonRound = String(vm.currentRound);
        container.dataset.seasonComplete = String(vm.postSeason.isSeasonComplete);
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderSeasonHub === 'function') {
        window.renderSeasonHub(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const prevVm = api.buildSeasonHubViewModel(options.state);
      const result = api.dispatchSeasonHubAction(action, options.engine);

      if (action.type === 'OPEN_EDIT_XI') {
        onNavigate('@05');
        return result;
      }
      if (action.type === 'OPEN_TRADE_DESK') {
        onNavigate('@11');
        return result;
      }
      if (action.type === 'PREPARE_AND_PLAY' && prevVm.nextMatch && !prevVm.nextMatch.xiReady) {
        onNavigate('@05');
        return result;
      }
      if (action.type === 'ENTER_FINALS') {
        onNavigate('@09');
        return result;
      }
      if (action.type === 'OPEN_SEASON_REVIEW') {
        onNavigate('@10');
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildSeasonHubViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCSeasonHub) {
      window.GCCSeasonHub.mountSeasonHub = mountSeasonHub;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCSeasonHub = window.GCCSeasonHub || {};
    window.GCCSeasonHub.mountSeasonHub = mountSeasonHub;
  }
})();
