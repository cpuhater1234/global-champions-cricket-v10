# v10.41 — earlier merged remainders

On develop after PR #34 (`543e803`, which followed PR #32 `9ef621c`).

- **PR #28 CSP**: `Content-Security-Policy` meta in the playable.
  `default-src 'none'`, inline script/style/eval only (the game itself; engine uses Function),
  `img/font/media` data:/blob:, `connect-src 'none'`, worker blob:,
  `base-uri`/`form-action 'none'`. Test asserts zero CSP violations
  (console + `securitypolicyviolation` events) and zero page errors
  through Continue career in Chromium, Firefox and WebKit, with a
  deliberately blocked external-image probe proving the violation
  detector fires in each engine (hard failure under
  `GCC_REQUIRE_BROWSERS`, as CI).
- **PR #29 legacy trade count**: engine owns the allowance —
  `seasonTradeCap` in the engine honours a recorded custom cap
  (`tradeAllowance`, `customTradeAllowance`, `dynasty.tradeAllowance`,
  `dynasty.tradeAllowanceByYear`) instead of assuming two, and
  `GCC8.read.tradeAllowance()` combines it with recorded deals or the
  transaction-ledger fallback (`seasonTradeCounts`). The hub adapter
  only reads the engine live; synthetic models mirror cap + ledger.
  Both parsers accept only a finite number or non-blank numeric string;
  booleans, arrays, blanks and `Infinity` fall back to default 2, and
  finite values are floored (1.5 → 1).
  Tests: cap 4 with 1 recorded or 1 logged deal → 3 remaining in the
  engine read, hub model, and Manager Brief, plus strict-parser cases.
- **Frozen dossier drift**: `playerDossier1041` canonical 90/80/65
  Elite/Good/Fair/Low (was 88/72/64 Elite/Star/Core/Squad/Fringe in
  the frozen `playerDossier.js`, which is not edited). Legacy recorded
  tier labels are recomputed. Contract `OvrTierBand` updated to match.
  Note: the old resolver *was* in the shipped playable (definition +
  call), contrary to the earlier ledger wording.
- **PR #25 audit** (from ledger/memory, original comment threads not
  re-read in this slice): PR #26 addressed rating-test boundaries,
  check.sh `if test -f` guards (gone — verified), and In form/XI Ready
  doc wording (present in design-system). The deferred item,
  ratingTier 90/80/65 fallback, is present in the shipped
  `playingXiSheet1037` and now asserted by `remainders_1041.py`.
  No other specific PR #25 finding is recorded in the ledger/memory;
  if CodeRabbit/Greptile threads hold more, they still need a
  thread-level re-audit before this row can be called fully sorted.
- **Route registry**: checked — no route-registry refactor exists in
  the repo or on develop (`routeBridge1029` is the current bridge;
  no `routeRegistry` source). Nothing to rebase; remains Phase 6
  architecture if the other agent's work ever lands.

- **Finals qualification**: engine read `GCC8.read.finalsQualification()`
  decides from the recorded regular-season position and `xiRules`
  qualifier count; the hub adapter consumes that decision only.
  `GCC8.read.finalsQualifiers()` exposes the same floored engine count;
  the 10.41 qualification snapshot, season stage/review copy, ladder
  snapshot, season-end archive and hub ladder mini/brief all consume
  it (no literal `<= 4` decision remains in 10.41). Tests temporarily
  set `xiRules().finalsQualifiers = 2` and prove engine, adapter
  qualification and ladder copy follow the count.

Screenshots: hub-1280.jpg, hub-320.jpg, focus-1280.jpg (real JPGs, no overflow; selected-nav focus ring captured).

- PR #33 superseded and gap-closed on `fix/v10.41-supersede-gaps`: PR #34 (543e803) had missed PR #33's escaped icon fallback, tokenised focus cascade, shadow-root positive-state parity, display-label tiers and test/doc hardening. Those are now carried in 10.41 without merging the closed PR #33: `shell1041.css` replaces the old raw-hex `!important` ring, `build1041.py` escapes the icon fallback, `playingXi1041.css` mirrors focus/target/positive states, and `remainders_1041.py` checks computed focus rings, selected-nav underline/halo, shadow parity including synthetic positive-state border and `::before` background, icon fallback and Hampshire fallback in Chromium/Firefox/WebKit. Owner decision visible emergency-XI advisory is implemented via engine `xiAdvisory`, hub brief and Playing XI rail warnings. Do not merge PR #33.
- PR #34 round: same-round pick swaps allowed (pick identity is round+original club; player overlap still blocked; test fixture is a genuinely valid R1-for-R1 package — both clubs in the lottery owning their own R1, clean trade ledger — asserting `packageProblem` returns `''` exactly); Playing XI rail renders advisoryWarnings visibly; qualification snapshot cleared on season change; supplied-state cap floored like engine; live XI advisory not attached to supplied models; CSP test uses securitypolicyviolation events with a deliberately blocked-resource probe in Chromium, Firefox and WebKit. Follow-up on `fix/v10.41-supersede-gaps`: engine + adapter trade-cap parsers tightened, engine qualifier count centralised for snapshot/screen/review/ladder/archive, adapter ladder mini/brief uses the same cut, dead post-season action branch removed.
