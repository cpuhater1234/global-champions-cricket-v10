# v10.44 hub density + PR #41 P2 fixes

Base: `develop` `199722d` (PR #41 merged). 10.43 stays parked on
`feat/v10.43-audit-remainders` (PR #37), reserved for Phase 6, so
this ships as 10.44 off the 10.42 playable. No engine/save changes;
frozen priors untouched, only the new 10.44 SHA256SUMS line added.

## Hub density (`shell1044.css`, `build1044.py`)

Desktop Season Hub: the summary occupied the main column and the
aside stacked Last Match / Manager Brief / Recent Results / Ladder
Mini beside a main column that emptied below the summary (rail
761px tall on the fixture save at 1280px). At >=1024px the summary
now spans the rail width and the aside panels flow in two columns
(1.55fr/1fr, the old column ratio); rail height 676px on the same
fixture, both columns filled. Aside landmark and DOM order are
preserved (no `display:contents`). `tests/hub_density_1044.py`
asserts full-width summary, two panel columns, height <720px,
landmark present, and no overflow/page errors at 320/390/1280.
Screenshots: `hub-1280.jpg`, `hub-390.jpg`, `hub-320.jpg`.

## PR #41 Greptile P2s (`tests/stress_migration_1042.py`)

1. Continue click gets dropped — `cont()` now waits for
   `GCC8.read.storageReady()` and an enabled Continue button, then
   retries the click (bounded by `WAIT_MS`) until career state loads.
2. Stress run can still hang — the stress loop is chunked: each
   `evaluate()` runs at most 250 guard iterations / 10s and returns
   to Python, which enforces the wall-clock deadline and a
   200-chunk cap between chunks; a parent-process watchdog kills the
   worker after `GCC_STRESS_DEADLINE_SECS` + 300s grace if the
   browser freezes inside a chunk.
3. Reload can outrun saving — final-save wait now requires
   `savePending()` false and `saveSucceeded()` true before the
   stored-value stability check and reload comparison.

## Verification

- `tests/hub_density_1044.py` in `scripts/check.sh` after
  `build1044.py`; full `bash scripts/check.sh` run on this branch.
- `tests/stress_migration_1042.py` remains standalone (seed-variable
  duration) and is run separately, not by `check.sh`.
