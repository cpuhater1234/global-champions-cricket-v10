// Determinism injection (Phase 1). Placeholders substituted by harness.py.
// Engine seed derives from Date.now(); selectRecommendedXI jitters with
// Math.random. Pin both before any game script runs.
(() => {
  const epoch = __EPOCH__;
  Date.now = () => epoch;
  let s = __RNG_SEED__ >>> 0;
  Math.random = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
})();
