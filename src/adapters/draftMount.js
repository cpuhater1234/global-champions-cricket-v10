(function () {
  function mountDraftRoom(container, options = {}) {
    if (!container) {
      throw new Error('mountDraftRoom requires a container element');
    }

    const api = typeof window !== 'undefined' ? window.GCCDraft : null;
    if (!api) {
      throw new Error('window.GCCDraft must be loaded before mountDraftRoom');
    }

    const onRouteTeamRoom = options.onRouteTeamRoom || (() => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('team');
      }
    });

    const onRouteOffseason = options.onRouteOffseason || (() => {
      if (typeof window !== 'undefined' && window.GCC8?.dispatch) {
        window.GCC8.dispatch('offseason');
      }
    });

    function render() {
      const vm = api.buildDraftRoomViewModel(options.state);
      if (container.dataset) {
        container.dataset.draftMode = vm.mode;
        container.dataset.draftRound = String(vm.currentRound);
        container.dataset.draftComplete = String(vm.isComplete);
      }

      if (typeof options.renderView === 'function') {
        options.renderView(container, vm, handleAction);
      } else if (typeof window !== 'undefined' && typeof window.renderDraftRoom === 'function') {
        window.renderDraftRoom(container, vm, handleAction);
      }
      return vm;
    }

    function handleAction(action) {
      const result = api.dispatchDraftRoomAction(action, options.engine);
      const nextVm = api.buildDraftRoomViewModel(options.state);

      if (action.type === 'ENTER_TEAM_ROOM' || nextVm.completionRoute === '@05' && action.type === 'ENTER_TEAM_ROOM') {
        onRouteTeamRoom();
        return result;
      }

      if (action.type === 'RETURN_TO_OFFSEASON') {
        onRouteOffseason();
        return result;
      }

      render();
      return result;
    }

    const initialVm = render();
    const handle = {
      getViewModel: () => api.buildDraftRoomViewModel(options.state),
      dispatch: handleAction,
      refresh: render,
      destroy() {
        if (container && 'innerHTML' in container) container.innerHTML = '';
      },
      initialVm,
    };

    if (typeof window !== 'undefined' && window.GCCDraft) {
      window.GCCDraft.mountDraftRoom = mountDraftRoom;
    }
    return handle;
  }

  if (typeof window !== 'undefined') {
    window.GCCDraft = window.GCCDraft || {};
    window.GCCDraft.mountDraftRoom = mountDraftRoom;
  }
})();
