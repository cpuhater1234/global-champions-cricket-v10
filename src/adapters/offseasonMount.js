import { buildOffseasonViewModel, dispatchOffseasonAction } from './offseason.js';

export function mountOffseasonHub(container, engine, options = {}) {
  if (!container || !engine) {
    throw new Error('mountOffseasonHub requires a container element and engine instance');
  }

  const onRouteDraftRoom = options.onRouteDraftRoom || ((phase) => {
    if (typeof engine.navigate === 'function') {
      engine.navigate('draft', { offseasonPhase: phase });
    }
  });

  const onRouteTeamRoom = options.onRouteTeamRoom || (() => {
    if (typeof engine.navigate === 'function') {
      engine.navigate('playing-xi');
    }
  });

  function render() {
    const vm = buildOffseasonViewModel(engine.state);
    container.dataset.offseasonPhase = vm.phase;
    container.dataset.offseasonYear = String(vm.year);

    if (typeof options.renderView === 'function') {
      options.renderView(container, vm, handleAction);
    } else if (typeof window !== 'undefined' && typeof window.renderOffseasonHub === 'function') {
      window.renderOffseasonHub(container, vm, handleAction);
    }
    return vm;
  }

  function handleAction(action) {
    const result = dispatchOffseasonAction(engine, action);
    const nextVm = buildOffseasonViewModel(engine.state);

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
  return {
    getViewModel: () => buildOffseasonViewModel(engine.state),
    dispatch: handleAction,
    refresh: render,
    initialVm,
  };
}
