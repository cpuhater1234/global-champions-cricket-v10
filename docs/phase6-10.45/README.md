# v10.45 Phase 6 slice 1 + PR #25 thread re-audit

Route registry as data: `src/adapters/routeRegistry1045.js` is the single
source of truth (15 routes + 6 aliases, frozen); `routeBridge1045.js`
consumes it, no hard-coded route table. Behaviour preserved from
routeBridge1029 (normalisation, scorecard legacy fallback, sync/lastRoute).

## PR #25 threads re-read 2026-12-28 (3 threads, all unresolved on GitHub)
1. Greptile P2 desktop form pill missing (playingXi1034.css:15) — STILL VALID
   on develop: only border-color set. Fixed in 10.45 (playingXi1045.css:
   1px solid + 999px radius + padding), test-asserted in phase6_1045.py.
2. CodeRabbit Minor same pill — fixed as above.
3. Greptile P2 rating colours not checked (rating_1034.py) — FIXED earlier
   in PR #26: computed colours asserted for rows/bench/XI across tiers.
