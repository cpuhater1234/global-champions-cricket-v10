# Broadcast screens (Phase 6 rollout)

Pure source renderers following `src/matchday/broadcast.js`:
host supplies read-only view-models (`contracts/*ViewModel.ts`)
and named actions; renderers escape every host value, invent no
stats (null → `—`), touch no globals/storage/engine, and emit
`data-action` controls for GameHost dispatch.

- Batch A: `renderHub` (ladder/fixtures/leaders/next match),
  `renderDraft`, `renderSigning`, `renderTrades`
- Batch B: `renderScorecard`, `renderResult`, `renderFinals`,
  `renderOffseason`, `renderDossier` (keeper text host-supplied,
  e.g. `Emergency WK · WK rating 11/100`), `renderLegacy`,
  `renderTitle`, `renderChooseClub`

Gate: `tests/broadcast_screens.py` — 12 screens × 320/390/1280,
overflow 0, pageerror 0, font ≥11px, targets ≥44px, computed
contrast ≥4.5:1 body / ≥7:1 table headers, focus ring,
reduced-motion. This fixes the Phase 5 smoke findings (9–10.5px
labels, ~1.0–2.41 contrast pairs) in the new renderers; legacy
patch-chain screens are unchanged until cutover wiring.
