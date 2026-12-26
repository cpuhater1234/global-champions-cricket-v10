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
One form vocabulary: ≥2 In form, ≥1 Finding rhythm, ≤−1 Quiet spell,
≤−2 Searching for form, else Steady.

Accessibility/QA shell (`qa1040.js` + `shell1040.css`): skip link to
the visible main content (hidden screens stay mounted, so the target
is the largest visible main and keeps its own id), heading guarantee,
two-colour `:focus-visible` ring, 44px table/selector targets,
forced-colours and reduced-motion rules, theme-color, global error
banner (reload, save untouched claim), and a save-size warning past
~3M chars or 80% storage quota, re-checked every 60s and on tab
return so in-session growth is caught, re-warning only after material
growth. Review-finding dispositions and earlier merged remainders are
tracked in `findings-ledger.md`.

Cross-browser: `tests/qa_1040.py` launches a Firefox/WebKit smoke
(title loads, QA shell + skip link present). Locally it skips honestly
where a binary is not installed; with `GCC_REQUIRE_BROWSERS=1` a
missing/unlaunchable browser is a hard failure instead of a skip. CI
(`.github/workflows/verify.yml`) installs chromium+firefox+webkit and
sets `GCC_REQUIRE_BROWSERS=1`, so a green CI run proves the smoke ran
in all three engines. Screenshots: hub 1280/320, error banner 1280
(real JPGs).
