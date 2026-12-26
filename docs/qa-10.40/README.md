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

Decision pending (owner): `xiProblem` returns `''` silently when the
available squad is infeasible (the emergency route). Whether to surface
a visible advisory under the primary action is left for the owner; not
changed here.

One tier scale: canonical 90/80/65 everywhere (UI elite/good/fair/low;
engine grade elite/strong/sound/weak maps 1:1; display labels
Elite/Strong/Sound/Weak), replacing 90/82/73/64 and dropping the fifth
display label (`Thin` removed). One form vocabulary: ≥2 In form, ≥1
Finding rhythm, ≤−1 Quiet spell, ≤−2 Searching for form, else Steady.

Accessibility/QA shell (`qa1040.js` + `shell1040.css`): skip link to
the visible main content (hidden screens stay mounted, so the target
is the largest visible main and keeps its own id), heading guarantee,
two-colour `:focus-visible` ring (3px dark outline at 0 offset + 5px
gold halo; mirrored in the Playing XI shadow root), 44px
table/selector targets (mirrored in the Playing XI shadow root),
forced-colours and reduced-motion rules (mirrored in the Playing XI
shadow root), theme-color, global error banner (reload, save untouched
claim), and a save-size warning past ~3M chars or 80% storage quota,
re-checked every 60s and on tab return so in-session growth is caught,
re-warning only after material growth, and deferring while the error
banner is up. Review-finding dispositions and earlier merged remainders
are tracked in `findings-ledger.md`.

Cross-browser: `.github/workflows/verify.yml` installs Chromium, Firefox
and WebKit and sets `GCC_REQUIRE_BROWSERS=1`. `tests/qa_1040.py` runs
Firefox/WebKit smoke plus the Hampshire `#f3d400` relative-OKLCH clamp /
`color-mix` fallback stripe check on those engines; with
`GCC_REQUIRE_BROWSERS=1` or under `CI`, a missing binary or failed
launch fails the test instead of skipping. Local runs skip only when a
browser binary is not installed. Screenshots: hub 1280/320, error
banner 1280, focused selected nav 1280 (`focus-1280.jpg`).
