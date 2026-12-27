# Open findings ledger (audited on v10.40-qa-a11y; updated on fix/v10.41-supersede-gaps)

Rule: a finding is sorted only when fixed in a named commit, shown
invalid with evidence, or explicitly accepted by Tom by name.
"Minor", "P2", "non-blocking", a confidence score, green CI, or a
rate-limited/skipped review never clears a finding by itself.

## PR #31 (v10.40 QA/a11y) — disposition

| Finding | Disposition |
| --- | --- |
| Greptile P1: tier format (`tier()` bare "A" vs "Tier A") | Specifics absent from the code (no `tier()`, no letter-tier strings in the playable). Hardened in 10.41: tests assert canonical 90/80/65 grade names and no letter tiers; display-label helper is four tiers 90/80/65 (`Thin` removed); design-system states the one naming scheme. Needs Greptile re-review to close. |
| Greptile P2: stale focus-outline line in design-system | Fixed in 10.41 (`src/styles/shell1041.css`, PR #33 gap closure): the 10.41 shell replaces the raw-hex `!important` gold rule with tokenised 3px dark outline at 0 offset + 5px gold halo; shell1031 keeps the selected-nav inset accent underline; all doc spots describe that ring. The frozen 10.40 playable is unchanged. |
| Raw hex / focus ring / shadow-root parity | Fixed in 10.41: `shell1041.css` uses tokens only (zero raw hex); the Playing XI shadow root receives matching focus ring, 44px targets, forced-colours, reduced-motion and positive-state rules via injected `playingXi1041.css`; `remainders_1041.py` verifies computed focus rings, selected-nav underline/halo, 44px targets, shadow parity and synthetic positive-state computed border + `::before` background in Chromium, Firefox and WebKit (PR #35 Greptile P2 closed). |
| Decision needed: `xiProblem` silent when infeasible | Resolved in 10.41 by owner decision: `xiProblem` stays empty for the emergency route (no softlock), `GCC8.read.xiAdvisory()` names the emergency, and the hub brief + Playing XI rail show it as visible advisory text; locked by `remainders_1041.py`. |
| Greptile P2: error-banner test counted nodes, not visibility | Fixed in `fdb5b0c`: `is_visible()` plus computed display/visibility/opacity and non-zero rect, for error and save banners. |
| Greptile P1: bowler injuries can stop careers (bowling-cover softlock) | Confirmed real, fixed in `8e0d5bd`: enforcement only when the available squad can comply; emergency bowling/keeper routes; regression tests for block, emergency lodge, and re-block. |
| Greptile P2: skip link points at a hidden target | Fixed in this change: skip target is the largest *visible* main (hidden screens stay mounted), the screen's own id is never overwritten, stale markers are cleared, activation focuses the visible target; test asserts target and focused element are visible. |
| Greptile P2: save warning misses in-session growth | Fixed in this change: re-check every 60s and on tab return, warn again after material growth (500k chars or +5% quota) instead of a once-ever latch, no nagging at a steady size; test covers warn, dismiss, steady-quiet, grown-rewarn. |
| CodeRabbit review pending / rate-limited on earlier heads | Not a finding, not clearance. Both boxes (Trigger review, Run Verify; never Autofix) must be re-ticked on the final head and the result read before merge. If rate-limited again with all known findings fixed, Tom's standing rule applies: do not wait, but say so plainly. |

## PR #32 (v10.40 findings follow-up) — disposition

| Finding | Disposition |
| --- | --- |
| CodeRabbit minor: periodic save warning can cover the error banner's Reload action | Fixed in this change: `checkSaveSize` defers while an error banner exists (periodic re-check raises it after), error banner z-index raised above save; test asserts deferral with the error banner up, then warning after removal. |
| CodeRabbit minor: unavailable storage estimate recorded as ratio -1 can re-warn with no material growth | Fixed in this change: ratio growth only counts from a recorded real ratio (`saveWarnedAtRatio >= 0`), -1 is never stored as a baseline, and the baseline is established silently once an estimate exists. Static test assert on the guard. |
| CodeRabbit minor / Greptile P2: growth-check test treated `checkSaveSize` quota errors as a pass | Fixed in this change: quota `setItem` failures now throw and fail the test; the `'quota'` pass-through is removed from both the synthetic setup and the growth step. |
| CodeRabbit Verify showed the previous head's result | Not clearance. Both boxes re-ticked on the final head; Verify/review state on that head must be read before merge. |

## Earlier merged remainders — still open, not sorted

These were merged past under speed/autonomy pressure and remain owed.
None may be described as sorted until fixed or accepted by Tom by name.

| Where | Remainder | Owning slice |
| --- | --- | --- |
| PR #25 (v10.34) | CodeRabbit minor/nitpick/trivial items and two Greptile P2s left at merge; PR #26 addressed follow-ups, but the exact unaddressed remainder has not been re-audited against the original comments. | Audited from ledger/memory in v10.41 (docs/remainders-10.41): PR #26 items verified present, deferred ratingTier fallback canonical and test-asserted. Original comment threads not re-read; thread-level re-audit still owed before calling fully sorted. |
| PR #28 (v10.37) | Greptile P2: no Content-Security-Policy on the playable HTML (shared with earlier releases). | Fixed in v10.41: CSP meta, zero violations in remainders_1041 across Chromium/Firefox/WebKit (hard fail under GCC_REQUIRE_BROWSERS). |
| PR #29 (v10.38) | Greptile P2: Manager Brief trade count hidden for older saves with a custom trade allowance. | Fixed in v10.41: engine `seasonTradeCap` honours recorded custom cap in `GCC8.read.tradeAllowance()` (adapter reads engine live, no recompute); strict parser accepts only finite number/non-blank numeric string; transaction-ledger fallback when `tradeDealsByYear` absent; recorded/logged/synthetic/parser shapes test-asserted. |
| Cross-browser | PR #32/#34 proved Firefox/WebKit smoke in CI; run 51934143752 on develop `543e803` is green with `qa_1040 firefox/webkit smoke OK` and `remainders_1041 firefox/webkit/chromium CSP OK`. 10.41 gap closure adds hard failure when `GCC_REQUIRE_BROWSERS=1`, under `CI`, or when a browser binary exists but fails to launch, plus icon fallback, focus ring, shadow parity and Hampshire `#f3d400` fallback checks in all three engines. Final-head CI must stay green. |
| Route registry | Roadmap rebase of the route-registry refactor (other agent) still outstanding; not present on develop. | Checked v10.41: no route-registry source exists in repo/develop; nothing to rebase. Phase 6 if it lands. |
| Frozen adapter drift | `src/adapters/playerDossier.js` still carries an old 88/72/64 tier resolver; frozen (build1013) and not in the shipped playable. | Fixed in v10.41 via playerDossier1041 (canonical tiers); frozen file untouched. |

## Gates still standing

- No push to `main`, no tag, no release without Tom's explicit approval.
- Frozen prior releases byte-identical; only the current version SHA256SUMS line moves.
- PR #31 (`v10.40-qa-a11y`) is already merged; its findings remain tracked above.
- This follow-up PR stays open/unmerged until the rows above are addressed or accepted by Tom, CI is green on the final head with all three browsers, and review state on that head has been read.
- The `xiProblem` infeasible-state advisory decision is implemented in 10.41 via engine `xiAdvisory` visible in the hub brief and Playing XI rail.

## PR #41 (stress/migration hardening) — disposition

PR #41 merged into develop (`199722d`) with three Greptile P2s open.
Fixed on `fix/pr41-p2s-hub-density` (v10.44 hub density slice),
`tests/stress_migration_1042.py`:

| Finding | Disposition |
| --- | --- |
| Greptile P2: Continue click gets dropped while saved-progress check runs | Fixed: `cont()` waits for `GCC8.read.storageReady()` + enabled Continue, retries click bounded by `WAIT_MS` until career state loads. |
| Greptile P2: stress run can still hang (deadline inside frozen evaluate) | Fixed: bounded evaluate chunks (250 iterations / 10s per chunk, 200-chunk cap, Python deadline between chunks) plus parent-process watchdog (`GCC_STRESS_DEADLINE_SECS` + 300s grace). |
| Greptile P2: reload can outrun saving | Fixed: final-save wait requires `savePending()` false and `saveSucceeded()` true before stability check/reload. |
| Hub density (audit remainder: desktop main column empties) | Fixed in v10.44 (`shell1044.css`): summary full width, aside panels two columns at >=1024px, landmark preserved; `hub_density_1044.py` asserts geometry at 320/390/1280. 10.43 remains parked/reserved for Phase 6. |
