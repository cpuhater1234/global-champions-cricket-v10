# Open findings ledger (audited on v10.40-qa-a11y; updated through v10.45 master gate)

PR #42–#44 dispositions and gate evidence:
`docs/master-gate-10.45/findings-ledger.md`.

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
| PR #25 (v10.34) | CodeRabbit minor/nitpick/trivial items and two Greptile P2s left at merge; PR #26 addressed follow-ups. | Closed in v10.45 (PR #43): all 3 original threads re-read. Desktop In-form pill (Greptile P2 + CodeRabbit Minor) still valid, fixed in `playingXi1045.css` (border/radius/padding, computed-style test); rating-colours P2 fixed earlier in PR #26. Thread-level re-audit no longer owed. |
| PR #28 (v10.37) | Greptile P2: no Content-Security-Policy on the playable HTML (shared with earlier releases). | Fixed in v10.41: CSP meta, zero violations in remainders_1041 across Chromium/Firefox/WebKit (hard fail under GCC_REQUIRE_BROWSERS). |
| PR #29 (v10.38) | Greptile P2: Manager Brief trade count hidden for older saves with a custom trade allowance. | Fixed in v10.41: engine `seasonTradeCap` honours recorded custom cap in `GCC8.read.tradeAllowance()` (adapter reads engine live, no recompute); strict parser accepts only finite number/non-blank numeric string; transaction-ledger fallback when `tradeDealsByYear` absent; recorded/logged/synthetic/parser shapes test-asserted. |
| Cross-browser | PR #32/#34 proved Firefox/WebKit smoke in CI; run 51934143752 on develop `543e803` is green with `qa_1040 firefox/webkit smoke OK` and `remainders_1041 firefox/webkit/chromium CSP OK`. 10.41 gap closure adds hard failure when `GCC_REQUIRE_BROWSERS=1`, under `CI`, or when a browser binary exists but fails to launch, plus icon fallback, focus ring, shadow parity and Hampshire `#f3d400` fallback checks in all three engines. Final-head CI must stay green. |
| Route registry | Roadmap rebase of the route-registry refactor (other agent) was outstanding; no source existed in repo/develop at v10.41. | Landed as Phase 6 slice 1 in v10.45 (PR #43, `195827f`): `routeRegistry1045.js` frozen data (15 routes + 6 aliases) consumed by `routeBridge1045.js`, automatic route tracking restored after Greptile P1. Phase 6 remainder: GameHost conversion, monolith split. |
| Frozen adapter drift | `src/adapters/playerDossier.js` still carries an old 88/72/64 tier resolver; frozen (build1013) and not in the shipped playable. | Fixed in v10.41 via playerDossier1041 (canonical tiers); frozen file untouched. |

## PRs #42–#44 and maintainability gaps

Full dispositions in `docs/master-gate-10.45/findings-ledger.md`.
Summary: PR #42 (v10.44 hub density, `cf5caf4`) fixed PR #41 stress
P2s; PR #43 (v10.45 route registry, `195827f`) fixed Greptile P1
route tracking + P2s before merge and closed the PR #25 re-audit;
PR #44 (master gate, `54f3e89`) fixed Greptile P1 storage race +
P2s before merge, leaving one P2 (gate docs had no
findings-ledger/audit records in repo), closed by the master-gate
ledger. Long-standing maintainability gaps closed in the same
change: `contracts/FinalsViewModel.ts` added to the `check.sh`
typecheck list (was the only contract missing; `shared.ts` is
covered transitively via LiveMatchday/SeasonHub imports), and
`tests/full.py` wired into `check.sh` retargeted from the
unversioned `GCC-Unified.html` to the current
`GCC-Unified-10.45.html` with result-validity and zero-page-error
asserts (passes standalone, ~12s).

## PR #34 trivial architecture note + Actions guard (v10.46)

| Finding | Disposition |
| --- | --- |
| CodeRabbit trivial (PR #34): engine qualification snapshot authority over Season Hub recommendation leaves a gap | Closed in v10.46: engine `finalsQualification()` strict-boolean recorded decision (crafted `"false"`/`1`/`{}` fall through to position vs qualifier count, unknown position null); UI `qualifiedForFinals()` delegates to engine; `finishRegularSeason()` clears stale snapshot and records the engine decision; Season Hub fallback strict-boolean/null. `tests/phase6_1046.py` asserts all shapes, zero page errors. Evidence `docs/phase6-10.46/`. |
| Actions storage 100% of Free 0.5 GB (2026-12-28) | This repo's verify workflow uploads no artifacts, so it is not the source today. Guard: concurrency cancels superseded PR verifies; `tests/actions_guard.py` caps any future artifact retention at 7 days and locks read-only permissions/timeout. Account cleanup/reset remains Tom/account action. |
| PR #46 review (5 threads): regex guard bypassable via job overrides / neighbouring-step retention; supplied-state-only qualification test | Fixed on the PR branch: `tests/actions_guard.py` parses `verify.yml` as YAML and validates effective per-job permissions (`contents: read` exactly), integer timeout 1..25, PR-only concurrency cancellation, and each upload step's own `with.retention-days` int in 1..7, with negative mutations asserted to fail (`pyyaml==6.0.2` pinned in CI). `tests/phase6_1046.py` adds live-state checks: fixture career Season Hub route/view-model matching engine qualification and standings, crafted live snapshot deciding by position, and round-14 replay through `finishRegularSeason()` recording a real boolean. CodeRabbit trivial/additional items beyond these threads were not accessible from the repo/ledger; no further items recorded there. |
| PR #46 new findings: concurrency group substring check accepts `github.run_id` (unique per run, defeats cancellation); README setup missing `pyyaml==6.0.2`; CodeRabbit Verify excluded club Season Review shows Finals Bracket first | Fixed on the PR branch: `tests/actions_guard.py` whitelists the exact group template `verify-${{ github.event.pull_request.number \|\| github.ref }}` (whitespace-insensitive) with run_id/run_attempt/reordered/renamed mutations rejected at workflow and job level; README setup pins `pyyaml==6.0.2`. Excluded-club bug reproduced live (6th, hub `@10` Season Review, click landed on `finals`): Dynasty `proceedPostSeason` wrapper resolved CPU finals then `specialGo('finals')`; `build1046.py` now resolves offscreen and opens Season Review directly, asserted in `tests/phase6_1046.py` (view/route `review`, finals `done` + champion, no Finals Bracket heading). Greptile supplied-state-only thread is stale: live-state checks already landed in the previous PR #46 fix commit. |
| PR #46 final findings: restored qualified=true at 6th routed to Season Review/archive; actions_guard scopes/fixtures/layouts; ledger blank line; stale-boolean coverage; Greptile live thread | Fixed on the PR branch: `proceedPostSeason` wrapper routes on engine `finalsQualification() === false` only, and matchday hub VM, season-complete banner/button, review title and campaign race label read the engine decision instead of position <= 4 -- restored qualified=true at 6th shows FINALS QUALIFIED / Enter Finals (@09), click enters Finals (stage ready) with no archive/history change, asserted live. `finishRegularSeason()` also clears `state.finals.qualifiedTopFour`; stale-boolean replays both outcomes asserted (stale false finishing 1st records true, stale true in both snapshot places finishing 6th records false). `tests/actions_guard.py` validates permissions/concurrency at both workflow and job scope (masked bad blocks rejected), self-tests run on a controlled synthetic fixture, and expression layouts are normalised (whitespace, quote style, comparison order, parentheses accepted; boolean/string-shorthand/`!= 'push'` rejected). Ledger table blank line removed. Greptile supplied-state-only thread verified stale: live-state checks in `tests/phase6_1046.py` are the verification, now including restored-decision routing. |

| PR #46 CodeRabbit minors: archive `finalsApp` by position; seed presented as finishing position; actions_guard double-quote conversion + identical workflow/job groups; Power Surge round-14 stale qualification | Fixed on the PR branch: `archiveSeason()` finalsApp, review outcome/mood/title and `userFinalsMatchPending()` read the engine decision (position fallback only), asserted live (recorded non-qualifier 1st archives `finals: false`); finals intro/context say "seeded" (non-qualifier shows real position, no seed-0 "0th"); `tests/actions_guard.py` drops double-quote conversion (double-quoted cancel expressions rejected both scopes) and requires the distinct `verify-job-...` job template (identical groups rejected, distinct group positive); round-14 `resimulatePowerSurge()` clears both snapshots and re-records the engine decision, asserted live with stale false in both places. |

## Gates still standing

- No push to `main`, no tag, no release without Tom's explicit approval.
- Frozen prior releases byte-identical; only the current version SHA256SUMS line moves.
- PR #31 (`v10.40-qa-a11y`) is already merged; its findings remain tracked above.
- This follow-up PR stays open/unmerged until the rows above are addressed or accepted by Tom, CI is green on the final head with all three browsers, and review state on that head has been read.
- The `xiProblem` infeasible-state advisory decision is implemented in 10.41 via engine `xiAdvisory` visible in the hub brief and Playing XI rail.
