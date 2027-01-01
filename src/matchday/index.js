/* Match-day slice step 1: composition + GameHost-shaped surface.
   createMatchday(deps) wires the extracted view-model and dispatch
   into the contract GameHost/routeBridge expect for route 'match':
   getViewModel(state), dispatch(action, context). hostDispatch adds
   GameHost's result normalisation (throws and non-object results
   become {ok:false,error}) without changing dispatch semantics.
   deps: {resolveClub, getState, host} — host may be a bundle
   {GCC, GCC8, GCCScorecards} or a function returning one, evaluated
   per default model read or dispatch. Both use the browser window
   when no host is injected; getState can override default model reads.
   Source-only under the 10.55 freeze: not yet wired into the
   playable; tests/matchday_slice.py gates equivalence. */
(function (root, factory) {
  const api = factory(root);
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.GCCMatchday = api;
})(typeof window !== 'undefined' ? window : null, function (root) {
  const viewModelModule = (typeof module !== 'undefined' && module.exports)
    ? require('./viewModel.js') : root.GCCMatchdayViewModel;
  const dispatchModule = (typeof module !== 'undefined' && module.exports)
    ? require('./dispatch.js') : root.GCCMatchdayDispatch;

  function createMatchday(deps) {
    const getHost = () => {
      const host = deps?.host;
      return typeof host === 'function' ? host() : host ?? root;
    };
    const vm = viewModelModule.createMatchdayViewModel({
      resolveClub: deps?.resolveClub,
      getState: () => typeof deps?.getState === 'function' ? deps.getState() : getHost()?.GCC?.state,
    });
    const disp = dispatchModule.createMatchdayDispatch({
      buildViewModel: vm.buildLiveMatchdayViewModel,
      host: getHost,
    });
    function hostDispatch(action, context) {
      let raw;
      try {
        raw = disp.dispatchLiveMatchdayAction(action, context);
      } catch (err) {
        return { ok: false, error: err && err.message ? String(err.message) : String(err) };
      }
      if (raw && typeof raw === 'object' && !Array.isArray(raw)) {
        if (raw.ok === false) {
          return Object.assign({}, raw, {
            ok: false,
            error: raw.error != null ? String(raw.error) : 'Action rejected',
          });
        }
        return Object.assign({}, raw, { ok: true });
      }
      return { ok: false, error: 'Action rejected' };
    }
    return Object.freeze({
      route: 'match',
      getViewModel: vm.buildLiveMatchdayViewModel,
      model: vm.buildLiveMatchdayViewModel,
      buildLiveMatchdayViewModel: vm.buildLiveMatchdayViewModel,
      dispatch: disp.dispatchLiveMatchdayAction,
      dispatchLiveMatchdayAction: disp.dispatchLiveMatchdayAction,
      hostDispatch,
    });
  }
  return { createMatchday };
});
