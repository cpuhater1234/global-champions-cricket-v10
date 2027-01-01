# Keeper surfaces in 10.55 — RELEASE-BLOCKING (record only, do not fix here)

Frozen reference: `releases/playable/GCC-Unified-10.55.html`
SHA-256 `60c1891b989f02653229e3ddefd53064507b45b40cfc78ff4dd1ae486406dc34`
(18,120 lines). `scripts/build1055.py` makes exactly three edits; only
two are keeper changes (`Emergency keeper` → `Emergency WK`, and the
Match Sheet rail rendering); the third is the build label.

Known visible bug: an emergency (stand-in) keeper can still be implied
to be a recognised keeper on surfaces below. Fix in the Playing XI /
hub rebuild slice, not on the frozen patch chain. This file is the
issue body of record; open it as a GitHub issue labelled
release-blocking and link it from the replay PR.

## Acceptance criteria

Test four states on **every** surface below with synthetic fixtures:
(1) natural keeper, (2) emergency keeper, (3) no keeper,
(4) `recognisedKeeper == null`. Only state (1) may imply a recognised
keeper (bare `WK`, `WK: <name>`, `Covered`, `Keeping`). States (2)–(4)
must say emergency / none / unavailable respectively.

## Surfaces (file:line in the 10.55 HTML unless noted)

Counts in the HTML: `keeper` 372 occurrences / 181 lines;
`recognisedKeeper` 7 / 6 lines; `Emergency WK` 3 / 3 lines
(title line 7, 16583, 17023); `WK` word 176 / 70 lines;
`keeping` 406 / 87 lines.

1. **Pills + aria-live** — 16826–16835 `pills(vm)`:
   `WK: ${keeperName}` / `WK: –`, mirrored in the `aria-live="polite"`
   live text. `keeperName` (16582) is `xiKeeper ?? emergency`, so an
   emergency keeper reads as plain `WK: <name>`. **Bug.**
2. **Batting-order / XI row tag** — 16810–16814 `playerIdentity(row)`:
   `<span class="gxi-tag gxi-wk" aria-label="Wicketkeeper">WK</span>`
   when `row.isResolvedKeeper`; 16399–16406 sets `isResolvedKeeper`
   for the emergency keeper too. **Bug** (Brett Lee case).
3. **Match Sheet rail** — 16582–16583 `keeperName`/`keeperLabel`
   (`WK in XI` / `Emergency WK · keeping N` / `Keeper check
   unavailable` / `No keeper`), rendered 17023. Fixed in 10.55 for
   emergency; natural state shows bare name under `KEEPER`.
4. **Team Room openQ** — 8888 `X.views.team`:
   `No specialist keeper in the squad. <name> takes the gloves
   (keeping N).` as `openQuestion` (8900); also 16537–16539
   `openQuestion` from `nextCommitment()`, rendered 16995–16997.
   Emergency wording correct here; verify null state.
5. **advisoryWarnings** — 16408–16415: engine `xiAdvisory`, else
   `No specialist wicketkeeper. <name> keeps (keeping N). The match
   can proceed.` / `No recognised wicketkeeper in XI.`; rendered
   16992–16994. Suppressed when `recognisedKeeper == null` (only
   `=== false` pushes) — verify that is intended.
6. **Balance text** — 16529–16535: `<name> keeps.` /
   `Keeper check unavailable.` / (emergency: empty) /
   `No wicketkeeper in the XI.`
7. **Legacy `#xiSelectionBrief`** — 4149–4151: `Keeper Covered/Needed`
   from `keeping>=65 || role==='WK-BAT'` only; emergency keeper shows
   `Needed`, null state indistinguishable from no keeper. **Check.**
8. **Player dossier / card `selectedMetric.keeping`** — 7527:
   `Keeping` / `Not a wicketkeeper` via `R.isKeeper(p)`; 7530 card
   stats `Keeping` for `WK-BAT`. Per-player, not XI state; verify
   emergency keeper's own card does not imply recognised status.
9. **Story fixture emergency** — 8908–8909: `emergency:{name,keeping}`
   passed to hub fixture; check rendering text.
10. **Source adapters** (pre-freeze, for the rebuild): latest
    `src/adapters/playingXi1033.js` lineage mirrors surfaces 1–6;
    `playingXi.js:153,160-161,243` older boolean-only version.
    Rebuild must use one keeper-state model for all surfaces.

## States matrix (current behaviour, to verify by fixture)

| Surface | Natural | Emergency | None | null |
|---|---|---|---|---|
| Pills/aria-live | `WK: name` | `WK: name` ✗ | `WK: –` | `WK: –`? |
| Row tag | `WK` | `WK` ✗ | — | — |
| Rail | name | `name · Emergency WK · keeping N` | `No keeper` | `Keeper check unavailable` |
| openQ | next commitment | gloves text | next commitment | ? |
| advisory | — | specialist text | no recognised | suppressed |
| Legacy brief | `Covered` | `Needed` | `Needed` | `Needed` |
