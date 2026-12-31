# Phase 1 differential replay harness

Reference: `GCC-Unified-10.54.html` (SHA-256 in `tests/differential/seeds.json`; harness refuses to run on mismatch).

10.54 replaces the recommended-XI `Math.random` jitter with deterministic state-seeded ordering, so the goldens were regenerated against 10.54; only the seeded fields differ from the 10.51 goldens.

Distribution decision: single-file HTML stays the release output. The rebuild develops against split `src/engine/` + `src/data/` modules; Phase 4 build inlines them back into one HTML. No runtime `fetch()` of data files.

Determinism: `inject.js` pins `Date.now` (engine seed source) and `Math.random` (engine randomness) via `add_init_script`; reference build unmodified. 10.54 recommended-XI jitter is deterministic from save state and player ID.

Scenario: `tests/full.py` entry points — new career, draft, recommended XI, 14 rounds. Outputs: seed, club, XI, results, table.

Normalization (`normalize.py`): canonical key order, floats/NRR 3dp, volatile fields stripped per `allowlist.json`.

Goldens: `tests/golden/{alpha,beta,gamma}.json`, immutable; regenerate only with explicit approval (`GCC_REGEN_GOLDEN=1`).

Tiers: smoke in `check.sh` (alpha rerun byte-identical + beta seeded-only diff, ~20s); full `GCC_DIFF_FULL=1` all 3 seeds. Calibration: reference vs itself = zero divergence (same-seed rerun gate).
