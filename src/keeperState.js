(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.GCCKeeperState = api;
})(typeof window !== 'undefined' ? window : null, function () {
  function resolveKeeperState(naturalKeeper, emergencyKeeper, recognisedKeeper) {
    if (naturalKeeper) return 'natural';
    if (emergencyKeeper) return 'emergency';
    if (recognisedKeeper == null) return 'unknown';
    return 'none';
  }

  function keeperView(naturalKeeper, emergencyKeeper, recognisedKeeper) {
    const state = resolveKeeperState(naturalKeeper, emergencyKeeper, recognisedKeeper);
    if (state === 'natural') {
      return {
        state,
        keeperName: naturalKeeper.name,
        keeperLabel: 'WK in XI',
        pillText: `WK: ${naturalKeeper.name}`,
        rowTag: true,
      };
    }
    if (state === 'emergency') {
      return {
        state,
        keeperName: emergencyKeeper.name,
        keeperLabel: `Emergency WK · keeping ${emergencyKeeper.keeping}`,
        pillText: `Emergency WK: ${emergencyKeeper.name}`,
        rowTag: false,
      };
    }
    if (state === 'unknown') {
      return {
        state,
        keeperName: null,
        keeperLabel: 'Keeper check unavailable',
        pillText: 'Keeper unavailable',
        rowTag: false,
      };
    }
    return {
      state,
      keeperName: null,
      keeperLabel: 'No keeper',
      pillText: 'No keeper',
      rowTag: false,
    };
  }

  return { resolveKeeperState, keeperView };
});
