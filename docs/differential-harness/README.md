# Phase 1 differential replay harness

Reference: `GCC-Unified-10.55.html` (frozen; build chain frozen at 10.55, no new patch scripts or playable builds) (SHA-256 in `tests/differential/seeds.json`; harness refuses to run on mismatch).

Re-pinned 10.54 → 10.55 with zero golden diff (all three goldens byte-identical; 10.55 is a keeper-label change only). Keeper leftovers are recorded, not fixed: see `keeper-surfaces-10.55.md` (release-blocking).

Ball-by-ball: `tests/differential/ballbyball.py` + `capture.js` capture every delivery event for seed alpha against 10.55 (playwright==1.55.0, the CI version). Two same-seed runs are byte-identical; a separate replay path consuming only the events reproduces the round-level golden's final match state, and the capture summary equals the golden (instrumentation does not perturb play). Standalone, not in `check.sh`.

Distribution decision: single-file HTML stays the release output. The rebuild develops against split `src/engine/` + `src/data/` modules; Phase 4 build inlines them back into one HTML. No runtime `fetch()` of data files.

Determinism: `inject.js` pins `Date.now` (engine seed source) and `Math.random` (engine randomness) via `add_init_script`; reference build unmodified. 10.54 recommended-XI jitter is deterministic from save state and player ID.

Scenario: `tests/full.py` entry points — new career, draft, recommended XI, 14 rounds. Outputs: seed, club, XI, results, table.

Normalization (`normalize.py`): canonical key order, floats/NRR 3dp, volatile fields stripped per `allowlist.json`.

Goldens: `tests/golden/{alpha,beta,gamma}.json`, immutable; regenerate only with explicit approval (`GCC_REGEN_GOLDEN=1`).

Tiers: smoke in `check.sh` (alpha rerun byte-identical + beta seeded-only diff, ~20s); full `GCC_DIFF_FULL=1` all 3 seeds. Calibration: reference vs itself = zero divergence (same-seed rerun gate).
