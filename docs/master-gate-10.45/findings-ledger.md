# Master gate findings ledger — v10.45

Record of the master release gate prep (PR #44, merged into develop
as `54f3e89`) so the gate result can be inspected from the repo.
Long-running findings live in `docs/qa-10.40/findings-ledger.md`;
this file covers the gate itself and PRs #42–#44.

Rule: a finding is sorted only when fixed in a named commit, shown
invalid with evidence, or explicitly accepted by Tom by name.
"Minor", "P2", "non-blocking", a confidence score, green CI, or a
rate-limited/skipped review never clears a finding by itself.

## Gate evidence

- `tests/master_gate_1045.py` (wired into `scripts/check.sh`):
  limited smoke, not every-screen, at 320/390/1280. Per-check
  coverage, exactly as asserted in the test:
  - Screens rendered and screenshotted (7 per width, 21 total):
    title, hub, stats, ladder, fixtures, leaders, Playing XI.
  - Zero page errors: asserted over the whole flow at each width
    (title through Playing XI).
  - Zero horizontal overflow: asserted only on hub, stats,
    ladder and fixtures — not on title, leaders or Playing XI.
  - Microcopy floor (11px shell / 10px XI shadow): asserted only
    on hub, stats, ladder, fixtures, leaders and Playing XI —
    not on title.
  - Route registry (15 routes, frozen, `season`/`team` present):
    asserted once per width on the title screen, before Continue.
  Draft, live, result, trade and dialog routes are not rendered
  by this smoke.
- Screenshots: the 21 JPGs from the gate run were delivered to Tom
  as a zip (`gcc-v10.45-master-gate.zip`); they are not committed
  to this folder. Regenerate locally from the smoke test if needed.
- Full `bash scripts/check.sh` exit 0 with `GCC_REQUIRE_BROWSERS=1`
  (Chromium/Firefox/WebKit smoke lines present) on the gate head.
- CI: PR #44 "Verify playable builds" run #747 succeeded
  (11m 7s) on final head `602f77c`.

## PR #42 (v10.44 hub density + PR #41 P2 fixes) — disposition

| Finding | Disposition |
| --- | --- |
| PR #41 Greptile P2s: unbounded `page.evaluate` in stress test; stress loop bounded by deadline only, not iteration count | Fixed in PR #42: bounded evaluate chunks (250 guard iterations / 10s per call), Python wall-clock deadline + 200-chunk cap, parent watchdog, per-chunk progress; Continue waits for storage-ready + enabled button; final-save wait requires save not pending and succeeded before reload comparison. |
| Hub desktop left column empties (v10.42 audit) | Fixed in v10.44: summary spans rail width, aside panels two columns at ≥1024px, rail 761px → 676px at 1280; `tests/hub_density_1044.py` asserts layout, landmark, no overflow/errors at 320/390/1280. |
| Review state at merge | Greptile 5/5, CI run #714 succeeded, both CodeRabbit boxes ticked. Merged as `cf5caf4`. |

## PR #43 (v10.45 Phase 6 slice 1 route registry + PR #25 pill fix) — disposition

| Finding | Disposition |
| --- | --- |
| Greptile P1: automatic route tracking broken (`current` never updated on normal navigation) | Fixed before merge: bridge wraps `GCC8.render`/`GCC8.dispatch`, syncs after host navigation, `window.GCCRoutes` pinned via accessor. Evidence as originally merged was weaker than first recorded here (a probe dispatch asserting only that `lastRoute` was truthy); strengthened in the PR #45 follow-up: `tests/phase6_1045.py` captures `lastRoute` before real button navigation (New career → Meet the franchises, no manual sync) and asserts it changes `title` → `chooseClub`. |
| Greptile P2s: shallow registry validation; frozen registry exposed mutable nested arrays | Fixed before merge: route entries deep-frozen, `hasOwnProperty` guards so `constructor`/`__proto__` cannot resolve; test asserts mutation fails. |
| Greptile P2s: build ran after `sha256sum -c` (tampered-build gap); pill test did not assert computed style | Fixed before merge: `build1045.py` moved before checksum verification in `check.sh`; pill test renders synthetic In-form row and asserts computed 1px solid border, 999px radius, padding. |
| PR #25 thread re-audit (owed since v10.34) | Closed in v10.45: all 3 original threads read. Desktop In-form pill (Greptile P2 + CodeRabbit Minor) still valid, fixed with border/radius/padding in `playingXi1045.css`; rating-colours P2 had been fixed in PR #26. |
| Review state at merge | Greptile re-review 5/5 (all 4 prior findings addressed), CI run #735 succeeded. Merged as `195827f`. |

## PR #44 (master gate + README current version) — disposition

| Finding | Disposition |
| --- | --- |
| Greptile P1: storage-clearing race in `tests/master_gate_1045.py` (reload could outrun init script, previous career survives) | Fixed before merge: test waits (15s bound) for `GCC8.read.storageReady()` + enabled Continue before clicking, replacing fixed sleep. |
| Greptile P2: assertions only checked visible text, non-UI routes missed | Fixed before merge: runtime asserts 15 routes, frozen registry, `season`/`team` present; smoke honestly renamed limited (draft/live/result/trade/dialog not rendered). |
| Greptile P2: README referenced `docs/master-gate-10.45/` evidence not in the PR | Partly fixed before merge (gate README added); remainder — no findings-ledger/audit records in repo — is this file. |
| Review state at merge | Greptile re-review 5/5, P1 + both P2s addressed, one new non-blocking P2 (this ledger) left at merge and closed by this change. CI run #747 succeeded. Merged as `54f3e89`. |

## Gate remainder (not findings)

- Tom plays one offseason on 10.45.
- Promote develop → main, tag/release, only on Tom's approval.
  `main` is still `d61ed37` (v1.0, GCC-Unified-10.34.html) and
  still carries the retirement crash until promotion.
- Phase 6 remainder: GameHost conversion, monolith split.
- Trivial PR #34 architecture note (engine qualification snapshot
  authority over Season Hub recommendation) still open.
- PR #37 (`feat/v10.43-audit-remainders`, head `408ab24`) closed unmerged;
  its carry-overs (Scorecard alignment, single keeper advisory preserving
  locked `10.41` `xiAdvisory()`, and `Next match` restore) are reimplemented in v10.48.
