# v10.40 QA + Accessibility (Roadmap Phase 4/5)

Game logic: engine `xiProblem` enforces bowling cover — at least
`xiRules.minBowlingOptions` (5) options covering 20 legal overs, so an
XI that cannot bowl its overs can no longer be lodged. Keeper decision:
recognised means keeping ≥ `xiRules.keeperMinKeeping` (65) whatever the
role label; a WK-BAT with keeping 0 does not count. Emergency routes
prevent injury softlocks: enforcement only bites when the available
(non-OUT) squad can actually comply. If injuries leave no recognised
keeper available, or fewer than 5 bowling options / under 20 overs of
cover in the whole available squad, the best XI stays lodgable —
emergency keeper and part-timers bowl, as the match model already
falls back to eligible non-keepers.

One tier scale: canonical 90/80/65 everywhere (UI elite/good/fair/low;
engine grade elite/strong/sound/weak maps 1:1), replacing 90/82/73/64.
Display-label helper tiers dropped from 5 to 4 (Thin removed). One form
vocabulary: ≥2 In form, ≥1 Finding rhythm, ≤−1 Quiet spell, ≤−2 Searching
for form, else Steady.

Accessibility/QA shell (`qa1040.js` + `shell1040.css`): skip link to
the visible main content (hidden screens stay mounted, so the target
is the largest visible main and keeps its own id), heading guarantee
(at least one visible or sr-only h1), two-colour `:focus-visible` ring
(3px dark outline, offset 0, gold halo), 44px table/selector targets,
forced-colours and reduced-motion rules, theme-color, global error
banner (reload, save untouched claim), and a save-size warning past
~3M chars or 80% storage quota, re-checked every 60s and on tab
return so in-session growth is caught, re-warning only after material
growth. Review-finding dispositions and earlier merged remainders are
tracked in `findings-ledger.md`.

Shadow-DOM Playing XI: focus ring, 44px targets, forced-colours,
reduced-motion, and positive form/state chips in
`--gcc-semantic-positive` (green) are injected via `window.playingXiCSS`
in `scripts/build1040.py`. Elite rating and selection stay cyan.

Cross-browser: `tests/qa_1040.py` launches Chromium, Firefox, and
WebKit. Missing binaries skip locally; when `CI` is set a failed or
missing launch is a hard failure. WebKit also checks relative-OKLCH /
color-mix fallback with Hampshire (`#f3d400`). Screenshots: hub
1280/320, error banner 1280, focus ring 1280 (real JPGs).

Pending owner decision: `xiProblem` returns `''` silently when
infeasible — whether to surface a visible advisory under the primary
action is tracked in `qa1040.js` (`DECISION NEEDED`) and the ledger.
