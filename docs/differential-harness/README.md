# Phase 1 differential replay harness

Reference: `GCC-Unified-10.51.html` (SHA-256 in `tests/differential/seeds.json`; harness refuses to run on mismatch).

CSS-only builds 10.52 and 10.53 do not change the 10.51 golden reference.

Distribution decision: single-file HTML stays the release output. The rebuild develops against split `src/engine/` + `src/data/` modules; Phase 4 build inlines them back into one HTML. No runtime `fetch()` of data files.

Determinism: `inject.js` pins `Date.now` (engine seed source) and `Math.random` (XI jitter) via `add_init_script`; reference build unmodified.

Scenario: `tests/full.py` entry points — new career, draft, recommended XI, 14 rounds. Outputs: seed, club, XI, results, table.

Normalization (`normalize.py`): canonical key order, floats/NRR 3dp, volatile fields stripped per `allowlist.json`.

Goldens: `tests/golden/{alpha,beta,gamma}.json`, immutable; regenerate only with explicit approval (`GCC_REGEN_GOLDEN=1`).

Tiers: smoke in `check.sh` (alpha rerun byte-identical + beta seeded-only diff, ~20s); full `GCC_DIFF_FULL=1` all 3 seeds. Calibration: reference vs itself = zero divergence (same-seed rerun gate).
