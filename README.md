# Global Champions Cricket

Cricket management game built around drafting, trades, team selection and seasons from 2008 to 2026. A fan project with real player and club names.

**Play now:** [Unified 10.54](https://github.com/cpuhater1234/global-champions-cricket-v10/releases/latest) is the current release (v1.3). Download `GCC-Unified-10.54.html` from the release assets, or use the [repository copy](releases/playable/GCC-Unified-10.54.html). For local HTTP testing run `python -m http.server 3000 --bind 127.0.0.1 --directory releases/playable` and open http://127.0.0.1:3000/GCC-Unified-10.54.html. Use a separate browser profile for experiments. Builds on the same origin share career storage (`gcc-save-v10`).

**Release state:** `main` holds v1.3 (the 10.54 build). Versions 10.35-10.54 are included (10.43 was parked; Phase 6 began in 10.45). The v1.3 GitHub Release ships `GCC-Unified-10.54.html` and `SHA256SUMS`; playable builds are pinned in `SHA256SUMS`.

## Branches

- `main` - released baseline (v1.3, the 10.54 build).
- `develop` - tested features collect here before release; current version 10.55.
- Short-lived feature/fix branches are reviewed by pull request against `develop` and squash-merged.

## Build and verify

Use Node 22, Python 3.12 and Chromium. From the repository root run

```sh
npm ci --ignore-scripts
python -m pip install playwright==1.55.0 pyyaml==6.0.2
python -m playwright install chromium
bash scripts/check.sh
```

Set CHROMIUM to a local browser executable to use an existing Chromium installation (honoured by most, not all, tests). Tests use disposable contexts and a loopback HTTP server. The saved 2008 test season is synthetic.

Each version is built by a versioned builder (`scripts/build10XX.py`) that transforms the previous playable HTML with exact, asserted string replacements and swaps in new versioned adapter/style sources (`src/adapters/*10XX.js`, `src/styles/*10XX.css`); earlier releases stay byte-identical and frozen. `scripts/check.sh` rebuilds every version, verifies `SHA256SUMS`, typechecks `contracts/` and runs the browser tests. Generated 10.6-10.16 rebuilds are gitignored and unpinned by design. Original modular JSX sources are unavailable; the engine is the minified `src/engine/build8.js` lineage embedded in the playable HTML.

Read [the integration contract](contracts/integration.md), [the design system](docs/design-system.md) and [build reconciliation](docs/reconciliation.md) (historical). The text floor is 11px on shell screens; Playing XI labels stay at 10px per docs/design-system.md. The engine owns cricket calculations, eligibility, standings and progression; screens consume read-only view-models and named actions. GameHost boundary landed in 10.47 (screen conversion and monolith split remain); a complete 19-season stress run and cross-browser testing remain open.

## Versions

### Unified 10.54

[Download the playable v10.54 HTML](https://github.com/cpuhater1234/global-champions-cricket-v10/releases/download/v1.3/GCC-Unified-10.54.html).

10.50 through 10.54, shipping as v1.3:

- **10.50** — phone fit at 520px and under: ladder and stats tables fill the card with no column overflow, and Draft Pool names wrap instead of truncating. Evidence in `docs/visual-10.50/`.
- **10.51** — Finals only reads and dispatches the live career. A supplied state that is not the live state returns `NON_LIVE_STATE`; no non-live bundle is evaluated.
- **10.52** — stats, leaders and ladder tables: paper header text on navy, cyan rank column, zebra rows. The toast is tap-through (`pointer-events: none`) so it no longer blocks taps on controls beneath it. Evidence in `docs/visual-10.52/`.
- **10.53** — phone tables fill the card again (10.52 left a 12px strip) and the last column has 8px of right padding. The 10.52 name truncation at 360px and under stays. The Phase 1 differential harness still references 10.51; these CSS builds do not change it.
- **10.54** — recommended XI is deterministic for a given save. A state-seeded ±7 rating jitter still applies, and player id breaks the remaining ties, so the pick no longer depends on random numbers or the browser's sort behaviour (tested in Chromium). Differential goldens were not regenerated.

No save format change across this range. The v1.3 download URL is published with the GitHub Release.

### Unified 10.49

[Download the playable v10.49 HTML](https://github.com/cpuhater1234/global-champions-cricket-v10/releases/download/v1.2/GCC-Unified-10.49.html).

Phone layout fixes: Fixtures result labels wrap in full at 320–429px (including 393px iPhone width) with no sideways scroll, 430px and wider unchanged; the toast sits above the bottom safe area on phones, clear of the header and stacked dialog footers (it can still briefly overlap draft controls). Restored Playing XI advisory test coverage (4 bowling options covering 20 overs; 5 options covering 18 overs). Evidence in `docs/visual-10.49/`. No game rules or save format changed.

### Unified 10.48

[Download the playable v10.48 HTML](https://github.com/cpuhater1234/global-champions-cricket-v10/releases/download/v1.1/GCC-Unified-10.48.html).

Bolt visual pass: AA contrast fixes on Signing Window DECLINED count (`--gcc-alert-on-paper: #9e331f`) and Draft Room `0/15` Squad Balance badge (`Wn()` contrast solver); 44px minimum height on all Draft Room player-name buttons; right-aligned fixture Scorecard column across 320/390/1280; single Playing XI keeper advisory preserving the locked `10.41` `Emergency XI advisory:` sentence (including `oversCapacity < 20` cover); restored Next match callout; removed literal `+` suffix on the KEEPER row. Evidence in `docs/bolt-10.48/`.

### Unified 10.47

[Download the playable v10.47 HTML](releases/playable/GCC-Unified-10.47.html).

Phase 6 slice 3: GameHost boundary inventory + first safe extraction. Frozen `window.GCCGameHost` (`contracts/GameHost.ts`) delegates routes, view-models and actions to the route registry bridge and emits route/action events. No game rules, save format or screen behaviour changed. Evidence in `docs/phase6-10.47/`.

### Unified 10.46

[Download the playable v10.46 HTML](releases/playable/GCC-Unified-10.46.html).

Phase 6 slice 2: qualification snapshot authority (trivial PR #34
architecture note). Engine `finalsQualification()` is the single
authority; recorded decisions count only as real booleans, crafted
truthy values fall through to position vs qualifier count; UI and
Season Hub delegate/fallback strict-boolean only; post-season
routing and hub displays follow the engine decision (restored
qualified=true at 6th enters Finals, never archived). Actions
guard: superseded PR verify runs cancelled, artifact retention
capped by test. Evidence in `docs/phase6-10.46/`. No save format
change.

### Unified 10.45

[Download the playable v10.45 HTML](releases/playable/GCC-Unified-10.45.html).

Phase 6 slice 1: route registry as data (15 routes + 6 aliases, frozen),
route bridge consumes it; PR #25 desktop form-pill remainder fixed and
test-asserted. Evidence in `docs/phase6-10.45/`; limited master-gate smoke
(title/hub/stats/leaders/ladder/fixtures/Playing XI) in `docs/master-gate-10.45/`. No save format or game rules changed.

### Unified 10.44

[Download the playable v10.44 HTML](releases/playable/GCC-Unified-10.44.html).

Season Hub density: deduped brief/fixtures/results/ladder from recorded
engine state. Evidence in `docs/hub-density-10.44/`.

### Unified 10.42

[Download the playable v10.42 HTML](releases/playable/GCC-Unified-10.42.html).

Every-screen audit polish, retirement-farewell crash fix, 10.34 save
migration and stress tests. Audit screenshots are regenerated locally by `tests/audit_1042.py` (not committed).

### Unified 10.34

[Download the playable v10.34 HTML](releases/playable/GCC-Unified-10.34.html).

Playing XI rating colours: row OVR in tier palette, bench OVR and XI Rating
in on-paper tier variants (≥4.5:1 on cream); "In form" moved off cyan text to
a neutral pill with cyan border/dot to avoid elite collision. Evidence in
`docs/rating-10.34/`. No save format or game rules changed.

### Unified 10.33

[Download the playable v10.33 HTML](releases/playable/GCC-Unified-10.33.html).

Engine ownership: one club resolver across Season Hub, Matchday/fixtures and
Playing XI, engine-owned XI eligibility thresholds (`xiRules`/`xiProblem`),
Match Sheet presentation colour with `color-mix` stripe fallback, token-based
colour maths, and the PR #20 carry-overs. Evidence in `docs/engine-10.33/`.
No save format or game rules changed.

### Unified 10.32

[Download the playable v10.32 HTML](releases/playable/GCC-Unified-10.32.html).

Interaction polish: Team Analysis rating palette (elite/good/fair/low),
grouped bars with 65/80/90 scale ticks, button hover/active tokens, icon
audit (dossier helmet and Skills batter glyph removed). Evidence in
`docs/interaction-10.32/`. No save format or game rules changed.

### Unified 10.31

[Download the playable v10.31 HTML](releases/playable/GCC-Unified-10.31.html).

Shell and club identity: the global shell joins the Bolt token system, club
colours drive the header crest/stripe and Match Sheet stripe with lightness
clamped so every club clears 3:1 contrast on both surfaces (fallback included
for browsers without relative OKLCH). Evidence in `docs/shell-10.31/`.
No save format or game rules changed.

### Unified 10.30

[Download the playable v10.30 HTML](releases/playable/GCC-Unified-10.30.html).

Review P2 fixes: Season Hub milestone fifties/hundreds return `null` (the engine never records them; no invented stats), and Playing XI dialog focus restore no longer races an early Tab or loses the opener in light-DOM mounts.

### Unified 10.29

[Download the playable v10.29 HTML](releases/playable/GCC-Unified-10.29.html).

Stabilisation: live Playing XI defects fixed (tag tones, advisory title, optional club/ground, single aria-live region, auto-pick via dispatch, dialog focus restore), the route/adapter bridge now actually attaches to the live engine, and the Season Hub adapter reads the real save shape (roster, XI, standings, injuries, ground) with no invented qualification or trades. Engine-threshold ownership deferred to a later slice.

### Unified 10.28

[Download the playable v10.28 HTML](releases/playable/GCC-Unified-10.28.html).

Design foundations: `docs/design-system.md` is the Bolt standard and
`src/styles/tokens.css` its token source, consumed by the Playing XI sheet
(shadow root) and the global shell. The sheet sits flush with the shell
(no box-in-box), focus is the two-colour ring (3px `--gcc-focus-ring-dark`
plus the light outer ring, matching `src/styles/tokens.css`), disabled
states use an explicit token, batting numbers are plain 1-11, and the Team analysis
dialog is scoped by an explicit `data-dialog` hook. Earlier releases are
unchanged. `tests/playing_xi_1028.py` covers surfaces, focus, disabled
CTA, dialog scoping, slot numbers, reduced motion, widths 320-1280 and
an all-club contrast sweep.

### Unified 10.27

[Download the playable v10.27 HTML](releases/playable/GCC-Unified-10.27.html).

Broadcast restyle of the Playing XI sheet: club identity from engine club colours, bench BAT/BWL, season-state/CTA correction (regular season complete vs finals), contrast fixes across clubs, and review fixes for keeper selection, hover scoping, `check.sh` index handling and the `CHROMIUM` override. No save format or game rules changed.

### Unified 10.26

[Download the playable v10.26 HTML](releases/playable/GCC-Unified-10.26.html).

Visual polish pass on the Playing XI & Bench Sheet: the sheet eyebrow no longer
repeats the club name, form/role/keeper copy is stated once, desktop
truncations wrap instead of ellipsising, there is a single Cancel Swap button,
the order controls are visually lighter, and the 320px layout keeps player
names readable with the shell header club block on its own row. The pitch rail
carries a subtle club-colour top stripe. The team-analysis dialog gains
label spacing and a bar-colour legend, and toasts sit at the top so they never
cover a dialog footer. No save format or game rules have changed.
`tests/playing_xi_1026.py` covers the polish assertions at 1280x900 and
320-390px alongside the full 10.25 behaviour suite.

### Unified 10.25

[Download the playable v10.25 HTML](releases/playable/GCC-Unified-10.25.html).

The Playing XI and Bench Sheet is now a rendered screen instead of the legacy
engine markup. The React team screen mounts it in a shadow root, the sheet
reads its data through the versioned v10.25 adapter
(`src/adapters/playingXi1025.js`), and every control goes through a named
engine command (`select`, `remove`, `move`, `swapIn`, `swapOut`, `cancelSwap`,
`clearXI`, `naturalOrder`, `teamAnalysis`, `inspect`, `cover` and `lodge`).
The original adapter and its Node fixture harness are unchanged.

The desktop table keeps the batting order with role, age, batting, bowling,
fielding and form columns. The paper pitch rail carries the XI rating, ground
balance check, keeper advisory, reserves and the primary lodge action. At
phone widths the table keeps the player and order controls and the rail
stacks below. Swaps are two-step: choose a bench player, then choose who makes
way. Focus returns to a sensible control after each re-render, every target is
at least 44x44px, and the layout does not overflow horizontally between 320px
and 1440px.

`tests/playing_xi.py` keeps the Node fixture harness; `tests/playing_xi_1025.py`
drives the live screen at 1280x900 and 320-390px through swaps, order moves,
removal, team analysis, the player dossier, auto-pick, reload persistence and
the finals return path. No save format or game rules have changed.

### Unified 10.24

[Download the playable v10.24 HTML](releases/playable/GCC-Unified-10.24.html).

Rain-shortened fixtures now show readable text on the match preview and toss
screens, for example `Reduced to 12 overs`, instead of `[object Object]`. The
weather helper still exposes the structured reduced-overs description and adds
a text formatter that reads the object's `overs` field.

`tests/rain_shortened.py` forces a 12-over fixture and checks the match preview
and post-toss reveal screen contain the reduced-overs copy and never
`[object Object]`. The same test fails on 10.23. No game rules or save format
have changed.

### Unified 10.23

[Download the playable v10.23 HTML](releases/playable/GCC-Unified-10.23.html).

Toasts are now visible. In 10.22, `#toast` sat inside hidden engine markup,
so the save-failure message fired but never appeared on screen. In 10.23 it
sits directly under the page body as a manual popover in the top layer.
While a modal dialog is open, the toast moves into that dialog so it remains
visible and is not made inert. It returns to the body when dismissed or when the modal closes or is replaced.

The hide timer uses the browser timer rather than the game clock, so messages
clear after 3.5 seconds even while the game is paused. A replacement message
gets its own full display time. No game rules or save format have changed.

`tests/toast_visible.py` forces a genuine local-storage save failure on the
season screen, home screen, with a modal open, and at 320px width. It checks
visibility, stacking, screen fit and timing. The same test fails on 10.22.
Screenshots are in `docs/toast-10.23/`. Screen-reader announcement and browsers
other than Chromium have not been manually verified.

Earlier versions 10.3-10.5 and 10.17-10.22 remain in `releases/playable/` and `SHA256SUMS` as frozen history. Versions 10.6-10.16 require rebuilding with `scripts/check.sh` and are not pinned.
