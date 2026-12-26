# Open findings ledger (audited on v10.40-qa-a11y; updated on fix/v10.40-qa-fixes)

Rule: a finding is sorted only when fixed in a named commit, shown
invalid with evidence, or explicitly accepted by Tom by name.
"Minor", "P2", "non-blocking", a confidence score, green CI, or a
rate-limited/skipped review never clears a finding by itself.

## PR #31 (v10.40 QA/a11y) — disposition

| Finding | Disposition |
| --- | --- |
| Greptile P1: tier format (`tier()` bare "A" vs "Tier A") | Specifics absent from the code (no `tier()`, no letter-tier strings in the playable). Hardened in this branch: tests assert the canonical 90/80/65 grade names and no letter tiers; the display-label helper is consolidated to 90/80/65 (four tiers, `Thin` removed); design-system states the one naming scheme. Needs Greptile re-review to close. |
| Greptile P2: stale focus-outline line in design-system | Fixed in this branch: `shell1040.css` global `:focus-visible` restored (without `!important`) to a 3px dark outline at 0 offset with a 5px gold halo; `shell1031.css` specificity keeps the selected-nav inset accent underline plus halo; all doc spots describe that shipped ring. |
| Greptile P2: error-banner test counted nodes, not visibility | Fixed in v10.40 base and kept: `is_visible()` plus computed display/visibility/opacity and non-zero rect, for error and save banners. |
| Greptile P1: bowler injuries can stop careers (bowling-cover softlock) | Confirmed real; fixed in v10.40 base (`e28c17f`): enforcement only when the available squad can comply; emergency bowling/keeper routes; regression tests for block, emergency lodge, and re-block. |
| Greptile P2: skip link points at a hidden target | Fixed in this branch: skip target is the largest *visible* main (hidden screens stay mounted), the screen's own id is never overwritten, stale markers are cleared, activation focuses the visible target; test asserts target and focused element are visible. |
| Greptile P2: save warning misses in-session growth | Fixed in this branch: re-check every 60s and on tab return, warn again after material growth (500k chars or +5% quota) instead of a once-ever latch, no nagging at a steady size; test covers warn, dismiss, steady-quiet, grown-rewarn. |
| Raw hex / focus ring / shadow-root parity | Fixed in this branch: `shell1040.css` uses tokens only (zero raw hex); the Playing XI shadow root receives the matching focus ring, 44px targets, forced-colours and reduced-motion rules via injected `playingXi1040.css`; tests cover the selected-nav focus ring, `focus-1280.jpg`, 44px targets, and shadow-root focus parity. |
| Decision needed: `xiProblem` silent when infeasible | Not fixed: `xiProblem` returns `''` silently when the available squad cannot comply; owner to decide whether to add a visible advisory under the primary action. TODO block left in `src/adapters/qa1040.js`. |
| CodeRabbit review pending / rate-limited on earlier heads | Not a finding, not clearance. Both boxes (Trigger review, Run Verify; never Autofix) must be re-ticked on the final head and the result read before merge. If rate-limited again with all known findings fixed, Tom's standing rule applies: do not wait, but say so plainly. |

## Earlier merged remainders — still open, not sorted

These were merged past under speed/autonomy pressure and remain owed.
None may be described as sorted until fixed or accepted by Tom by name.

| Where | Remainder | Owning slice |
| --- | --- | --- |
| PR #25 (v10.34) | CodeRabbit minor/nitpick/trivial items and two Greptile P2s left at merge; PR #26 addressed follow-ups, but the exact unaddressed remainder has not been re-audited against the original comments. | Re-audit PR #25/#26 comment threads, fix or list for Tom's acceptance. |
| PR #28 (v10.37) | Greptile P2: no Content-Security-Policy on the playable HTML (shared with earlier releases). | Architecture/release hardening; a CSP must not break the single-file game or saves — needs its own tested slice. |
| PR #29 (v10.38) | Greptile P2: Manager Brief trade count hidden for older saves with a custom trade allowance. | Next hub/trade slice; read the allowance from the engine ledger for legacy save shapes, with a synthetic legacy-save test. |
| Cross-browser | Firefox/WebKit smoke was skipped locally; no CI matrix on the earlier heads. Addressed in this branch: `verify.yml` installs Chromium/Firefox/WebKit and `qa_1040.py` fails under `CI` on a missing binary or launch failure, including the Hampshire `#f3d400` relative-OKLCH clamp/`color-mix` fallback check. Close only on a green CI run with all three engines on the final head. | Phase 5 remainder; local runs still skip only when a browser binary is absent. |
| Route registry | Roadmap rebase of the route-registry refactor (other agent) still outstanding; not present on develop. | Phase 6 architecture, preserving D1–D8/D16, wk+, icons and `GCC8_SAVE_CODEC`. |
| Frozen adapter drift | `src/adapters/playerDossier.js` still carries an old 88/72/64 tier resolver; frozen (build1013) and not in the shipped playable. | Remove/replace only via a new versioned source, never by editing the frozen file. |

## Gates still standing

- No push to `main`, no tag, no release without Tom's explicit approval.
- Frozen prior releases byte-identical; only the 10.40 SHA256SUMS line moves.
- This follow-up PR stays open/unmerged until the rows above are
  addressed or accepted by Tom, CI is green on the final head, and
  review state on that head has been read.
- The `xiProblem` infeasible-state advisory decision remains with the
  owner; not implemented in this branch.
