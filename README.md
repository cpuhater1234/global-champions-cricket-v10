# Global Champions Cricket

The current rollback baseline is [Unified 10.4](releases/playable/GCC-Unified-10.4.html). Download the raw HTML to play. For local HTTP testing run `python -m http.server 3000 --bind 127.0.0.1 --directory releases/playable` and open http://127.0.0.1:3000/GCC-Unified-10.4.html. Use a separate browser profile for experiments. Builds on the same origin share career storage.

## Branches

- main holds the 10.4 baseline, tagged v10.4.
- develop collects tested features before release.
- feature/finals-bracket contains [Unified 10.5](releases/playable/GCC-Unified-10.5.html), its engineering preview and the [Finals contract](contracts/FinalsViewModel.ts).
- feature/engine and feature/ui start at the same 10.4 baseline.

## Build and verify

Use Node 22, Python 3.12 and Chromium. From the repository root run

```sh
npm ci --ignore-scripts
python -m pip install playwright==1.55.0
python -m playwright install chromium
bash scripts/check.sh
```

Set CHROMIUM to a local browser executable to use an existing Chromium installation. Tests use disposable contexts and a loopback HTTP server. The saved 2008 test season is synthetic.

Build 14 supplies the bundled game. Build 8 supplies the two extracted modules in src/engine/build8.js. The build scripts apply the integration changes, then add the Screen 13 adapter and embedded styles. Original modular JSX sources are unavailable. The earlier 10.3 checkpoint is releases/playable/GCC-Unified.html. The two original tags identify the same import commit containing both inputs.

Read [the integration contract](contracts/integration.md) and [build reconciliation](docs/reconciliation.md). Historical handoff instructions describe prior work. The current scorecard and Finals bridges cover specific screens. Full GameHost conversion, a complete 19-season stress run and cross-browser testing remain open.

## Unified 10.23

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

## Unified 10.24

[Download the playable v10.24 HTML](releases/playable/GCC-Unified-10.24.html).

Rain-shortened fixtures now show readable text on the match preview and toss
screens, for example `Reduced to 12 overs`, instead of `[object Object]`. The
weather helper still exposes the structured reduced-overs description and adds
a text formatter that reads the object's `overs` field.

`tests/rain_shortened.py` forces a 12-over fixture and checks the match preview
and post-toss reveal screen contain the reduced-overs copy and never
`[object Object]`. The same test fails on 10.23. No game rules or save format
have changed.

## Unified 10.26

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

## Unified 10.25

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

## Unified 10.5

After building the XI preview, scripts/release105.py extracts Screen 09 from design/stitch/finals.html, compiles its styles with the pinned Tailwind dependency and mounts it through src/adapters/finalsMount.js. The preview fixture is excluded. Clubs outside the top four see the completed CPU bracket before Season Review.

The release checks run scoring, save and scorecard regressions on the new file. tests/finals.py exercises the bracket, simulated injury cover decisions and reloads at both pending fixtures. The cover dialog uses Cancel to decline. A squad with fewer than eleven fit players still needs a valid XI to proceed.

## Unified 10.28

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

## Unified 10.31

Shell and club identity: broadcast header and nav from the design tokens,
club colour stripe from the engine's club record, neutral crest default,
duplicate season/club and team-sheet headings removed, "Selectors' desk"
renamed to "Match Sheet". `tests/shell_1031.py` covers it.
