/* Match-day slice step 1: dispatch extracted verbatim from
   src/adapters/liveMatchday1038.js. deps.buildViewModel is the
   extracted view-model builder; deps.host supplies the engine
   globals the adapter read from window ({GCC, GCC8, GCCScorecards}),
   which is the GameHost bundle shape. Semantics unchanged:
   invalid action -> {ok:false}, illegal action throws (GameHost
   normalises that to a rejection; see index.js hostDispatch). */
(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.GCCMatchdayDispatch = api;
})(typeof window !== 'undefined' ? window : null, function () {
  function createMatchdayDispatch(deps) {
    const buildLiveMatchdayViewModel = deps.buildViewModel;

  function dispatchLiveMatchdayAction(action, engineOverride) {
    const host = (typeof deps.host === 'function' ? deps.host() : deps.host) || {};
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Live Matchday action.' };
    }

    const G = engineOverride?.GCC || host.GCC || null;
    const X = engineOverride?.GCC8 || host.GCC8 || null;
    const state = engineOverride?.state || G?.state || {};
    const vm = buildLiveMatchdayViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'SET_SIM_SPEED') return a.speed === action.speed;
      if (action.type === 'SELECT_BOWLER' || action.type === 'OPEN_PLAYER_DOSSIER') {
        return a.playerId === action.playerId;
      }
      return true;
    });

    if (!allowed) {
      throw new Error(`Illegal Live Matchday action ${action.type} in stage ${vm.stage}`);
    }

    if (typeof engineOverride?.applyLiveMatchdayAction === 'function') {
      engineOverride.applyLiveMatchdayAction(action);
      return { ok: true };
    }

    const m = (state.liveMatch = state.liveMatch || state.match || {});
    switch (action.type) {
      case 'SET_SIM_SPEED':
        m.simSpeed = action.speed;
        break;
      case 'ACTIVATE_POWER_SURGE':
        if (typeof G?.activatePowerSurge === 'function') G.activatePowerSurge();
        else {
          const inn = m.currentInnings || m;
          const ov = Math.floor(Number(inn.balls ?? 0) / 6);
          inn.surgeActive = true;
          inn.surgeStartOver = ov;
          inn.surgeEndOver = ov + 2;
        }
        break;
      case 'SELECT_BOWLER':
        if (typeof G?.selectNextBowler === 'function') G.selectNextBowler(action.playerId);
        else {
          m.pendingBowlerSelection = false;
          const chosen = (m.bowlerOptions || []).find((b) => Number(b.playerId ?? b.id) === action.playerId);
          if (chosen) m.currentBowler = chosen;
        }
        break;
      case 'PLAY_NEXT_BALL':
        if (typeof G?.playNextBall === 'function') G.playNextBall();
        else if (X?.dispatch) X.dispatch('playBall');
        break;
      case 'SIM_OVER':
        if (typeof G?.simOver === 'function') G.simOver();
        else if (X?.dispatch) X.dispatch('simOver');
        break;
      case 'SIM_INNINGS':
        if (typeof G?.simInnings === 'function') G.simInnings();
        else if (X?.dispatch) X.dispatch('simInnings');
        break;
      case 'SIM_MATCH':
        if (typeof G?.simMatch === 'function') G.simMatch();
        else if (X?.dispatch) X.dispatch('simMatch');
        break;
      case 'OPEN_FULL_SCORECARD':
        if (host.GCCScorecards?.dispatch) {
          host.GCCScorecards.dispatch({ type: 'OPEN_SCORECARD', matchId: vm.matchId });
        } else if (X?.dispatch) {
          X.dispatch('scorecard', [vm.matchId]);
        }
        break;
      case 'VIEW_MATCH_RESULT':
        if (X?.dispatch) X.dispatch('matchResult', [vm.matchId]);
        break;
      case 'OPEN_PLAYER_DOSSIER':
        if (X?.dispatch) X.dispatch('player', [action.playerId]);
        break;
      default:
        return { ok: false, error: `Unhandled Live Matchday action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

    return { dispatchLiveMatchdayAction, dispatch: dispatchLiveMatchdayAction };
  }
  return { createMatchdayDispatch };
});
