(function(){
  function mountOffseasonHub(container, options = {}) {
    if (!container) {
      throw new Error('mountOffseasonHub requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCOffseason : null;
    if (!api) {
      throw new Error('window.GCCOffseason must be loaded before mountOffseasonHub');
    }

    const onRouteDraftRoom = options.onRouteDraftRoom || ((phase) => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch(phase === 'lottery' ? 'draftLottery' : 'draft');
      }
    });

    const onRouteTeamRoom = options.onRouteTeamRoom || (() => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('team');
      }
    });

    function render() {
      const vm = api.buildOffseasonViewModel(options.state);
      if (container.dataset) {
        container.dataset.offseasonPhase = vm.phase;
        container.dataset.offseasonYear = String(vm.year);
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderOffseasonHub === 'function') {
        window.renderOffseasonHub(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchOffseasonAction(action, options.engine);
      const nextVm = api.buildOffseasonViewModel(options.state);

      if (
        action.type === 'START_DRAFT_DRAW' ||
        action.type === 'START_ANNUAL_DRAFT' ||
        nextVm.phase === 'lottery' ||
        nextVm.phase === 'draft'
      ) {
        onRouteDraftRoom(nextVm.phase);
        return result;
      }

      if (action.type === 'ENTER_TEAM_ROOM') {
        onRouteTeamRoom();
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildOffseasonViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCOffseason) {
      window.GCCOffseason.mountOffseasonHub = mountOffseasonHub;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCOffseason = window.GCCOffseason || {};
    window.GCCOffseason.mountOffseasonHub = mountOffseasonHub;
  }
})();
