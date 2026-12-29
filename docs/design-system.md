# GCC design system — the Bolt standard

Source of truth for every screen. Anything old becomes this standard; new
screens compose it, they do not restyle around it. Tokens live in
`src/styles/tokens.css` and are a versioned API: rename or remove a token
only with a migration note here.

## Principles

1. **Legibility first.** Broadcast graphics survive a glance: one hero per
   screen, at most three hierarchy levels, decision data primary, detail
   progressive (3–4 layers: headline → key numbers → descriptors → dossier).
2. **One system.** One colour/type/spacing/motion language game-wide. A
   screen that needs its own override block is a bug in the system, not a
   licence to fork it.
3. **League base, club accent.** The league owns the neutral indigo/navy
   base; the managed club appears as accent (stripe, border, primary CTA
   fill) — never as a full-surface recolour.
4. **Opinionated components.** States (hover, focus, disabled, selected,
   alert), variants and accessibility are baked into the component, not
   re-decided per screen.
5. **Semantic tokens only in product code.** Three tiers — primitive
   (`--gcc-navy-900`), semantic (`--gcc-surface-base`), component
   (`--gcc-cta-bg`). Screens reference semantic/component tokens; primitives
   exist so semantics have one place to change.

## Colour roles

| Role | Token | Value | Use |
|---|---|---|---|
| Surface base | `--gcc-surface-base` | `#0c151c` | Page/shell background. The one navy. |
| Surface raised | `--gcc-surface-raised` | `#162338` | Header bands, hover rows. **One** step above base, maximum. |
| Surface sunken | `--gcc-surface-sunken` | `#0b1524` | Wells inside raised surfaces only. |
| Text primary | `--gcc-text-primary` | `#e8eef8` | Body text on dark. |
| Text muted | `--gcc-text-muted` | `#9aadc2` | Meta/descriptors on dark (≥4.5:1 on base). |
| Accent (league) | `--gcc-accent` | `#3ec6e0` | Eyebrows, links, positive emphasis, selection. |
| Accent soft | `--gcc-accent-soft` | `#7ad7e8` | Accent text on dark (≥4.5:1). |
| Focus | `--gcc-focus-ring-dark/-light` | `#0c151c` + `#e7a842` | **Two-colour ring everywhere: 3px solid dark (`#0c151c`) outline at 0 offset, gold (`#e7a842`) halo via `box-shadow: 0 0 0 5px`.** Dark outline contrasts paper, gold halo contrasts indigo. Cyan/gold alone are ~1.8-2:1 on paper (fail 3:1 non-text); the dark outline fixes a v10.27 fault (cyan focus on paper rail). Canonical implementation: `src/styles/shell1041.css`; mirrored in the Playing XI shadow root. |
| Primary CTA (league) | `--gcc-cta-bg` | `#e7a842` | Gold when no club context. |
| Primary CTA (club) | `--gcc-club` | club `c` | Club fill with contrast-solved `--gcc-on-club` text (≥4.5:1, all clubs incl. Stars). |
| Advisory/blocker | `--gcc-alert` | `#c75649` | Clay, advisories and blockers only. Text form `--gcc-alert-text #e07a6e` on dark. |
| Paper | `--gcc-paper` | `#f3efe5` | Pitch rail / team-sheet paper. |
| Paper subtle | `--gcc-paper-subtle` | `#e8e2d5` | Wells on paper. |
| On paper | `--gcc-on-paper` | `#0c151c` | Text on paper (14.28:1). |
| On paper muted | `--gcc-on-paper-muted` | `#4d5a59` | Meta on paper (≥4.5:1). |
| Disabled | `--gcc-disabled-bg/-text` | `#2a3644` / `#8fa3b8` | Explicit token. Never opacity-faded brand colour. |
| Border | `--gcc-border` | `#3a4f66` | Single border colour on dark. |

Rules: gold is CTA + focus only. Clay is advisory/blocker only. Cyan is the
league accent (emphasis/selection), never focus, never a surface. Club
colour is accent/CTA only, always with the contrast solver for text on it
and on paper.

## Surfaces and elevation

- **Maximum one nested step.** Page base → one raised band *or* paper rail.
  No box-in-box: a sheet sits flush with the shell; a table is distinguished
  by its header band and row dividers, not by a card inside a card.
- One border per region. Radius scale: `--gcc-radius-sm 4px` (controls),
  `--gcc-radius-md 8px` (panels/rail), pill `9999px` (tags/pills only).
- Shadow is for dialogs/toasts only, never for in-page cards.

## Typography

- Display: Barlow Condensed 700/800 — hero numbers, screen titles.
  `--gcc-type-display` clamp(24px,3vw,36px); hero rating 30px.
- Body/UI: Inter. Name 14/19 600 (13px ≤480px, never smaller);
  body 12–13px; meta/labels 10px minimum, uppercase, tracking
  `--gcc-tracking-label 0.09em` (one value, no drift).
- Numbers are tabular (`font-variant-numeric: tabular-nums`) everywhere
  they align. Batting order is plain `1`–`11`, never `01`.
- Three hierarchy levels per screen: hero → section label → row/meta.

## Spacing

4px base. `--gcc-space-1..6` = 4/8/12/16/24/32. Gutters come from tokens,
not per-screen values. Touch targets ≥44×44px, always.

## Components (inventory + states)

Button (primary/ghost/secondary/icon; hover, focus-visible two-colour
ring — 3px dark outline at 0 offset + 5px gold halo, see Colour roles —
disabled token), Pill (ready/incomplete/info), Tag (positive/neutral/alert,
WK), Table row (hover raised, selected club stripe, out-of-role clay),
Paper rail (header, balance well, callout advisory/blocker, bench rows,
CTA footer), Dialog (explicit `data-dialog="<kind>"` hook — never
hashed-class or `:has()` matching; scoped CSS per kind), Toast (never
covers dialog footer), Banner (swap/selection states), Order controls
(44px, muted until hover/focus).

Every component: keyboard reachable, visible focus, `prefers-reduced-motion`
honoured (transitions ≤120ms, removed under reduced motion), aria labels
for icon-only controls, live regions announce summaries not whole blocks.

## Accessibility gates (WCAG 2.2 AA)

Text ≥4.5:1, large text ≥3:1, non-text/focus ≥3:1; visible focus;
320px reflow with no horizontal scroll and no name truncation;
targets ≥44px; contrast sweep across **all clubs** (incl. Melbourne Stars)
for club-coloured elements; hover states meet the same contrast as rest.

## Migration order (game-wide)

1. Shell, header and club identity (v10.31).
2. Interaction polish: button states, icons, Team Analysis rating palette (v10.32).
3. Engine ownership of rules now decided in adapters (v10.33).
4. Playing XI polish (v10.34), including Playing XI rating colours (XI Rating and row OVR).
5. Screens: season hub and matchday, scorecard and finals, dossier and
   management, draft/signing/trade, title/club choice/legacy.
6. Compact mobile selection (320-390px).

Each migration: consume tokens, delete screen-local overrides, add the
acceptance checks below for that screen, keep earlier playable releases
byte-identical, version the new playable file.

### Rating UI tiers (v10.32, Team Analysis)

| Tier | Cutoff | Token | Value |
|------|--------|-------|-------|
| elite | ≥90 | `--gcc-rating-elite` | `#3ec6e0` |
| good | ≥80 | `--gcc-rating-good` | `#8fbd73` |
| fair | ≥65 | `--gcc-rating-fair` | `#c9b896` |
| low | <65 | `--gcc-rating-low` | `#9aadc2` |

Gold (`#e7a842`) remains CTA + focus-ring-light only. Clay is never a rating colour.
Playing XI sheet had no tier-coloured elements in v10.32; v10.34 adds row OVR (dark tokens), bench OVR and XI Rating (on-paper variants `--gcc-rating-*-on-paper`, all ≥4.5:1 on cream).

### Scale ticks

Team Analysis and draft analysis bars carry ticks at 65, 80 and 90, drawn above the fill.
Bars are `value / 99` wide (engine meter default `max=99`), so ticks sit at 65/99, 80/99 and 90/99.

### One-job-per-hue contract (v10.37)

Cyan/teal = interactive selection, active tab, WK pill, elite tier. Green =
positive/win/In-form dot/ready. Gold = primary CTA, silverware, current-user
highlight, focus halo. Clay/red = loss, wicket, unavailable/injury,
destructive. Muted slate = secondary metadata/inactive. Semantic tokens
`--gcc-semantic-*` in `shell1037.css` name these roles; screens must not
reassign a hue to a second job.

### Cyan

Elite uses the same cyan as `--gcc-cyan-500`, which is also the accent (selected nav underline).
Positive form ("In form") formerly used `--gcc-cyan-300`, colliding with elite cyan.
From v10.34 the desktop Form column shows it as neutral text with a cyan dot and
no pill; the narrow layout keeps the bordered pill with its dot. "XI Ready" is a
cyan-bordered pill with neutral text and no dot. A bare elite OVR number therefore
cannot be confused with either.

### WCAG contrast (rating tokens)

| Token | Hex | On indigo `#0c151c` | On cream `#f3efe5` |
|-------|-----|---------------------|-------------------|
| elite (before gold `#e7a842`) | `#3ec6e0` (was `#e7a842`) | 9.09:1 (was 8.84:1) | 1.77:1 (was 1.81:1) |
| good (before green `#8fbd73`) | `#8fbd73` | 8.51:1 | 1.89:1 |
| fair (before paper `#f3efe5`) | `#c9b896` (was `#f3efe5`) | 9.46:1 (was 16.05:1) | 1.70:1 (was 1.00:1) |
| low (before muted `#acb6b6`) | `#9aadc2` (was `#acb6b6`) | 8.01:1 (was 8.88:1) | 2.00:1 (was 1.81:1) |

Text uses these colours only on indigo/dark surfaces (≥4.5:1). They are not used as text on cream.

Deferred from v10.31, resolved in v10.33 (engine ownership):

- one club resolver (`src/adapters/clubResolver1033.js`) across Season Hub,
  Matchday/fixtures and Playing XI; identity is the stable abbreviation key,
  display-name renames and mutated abbreviations resolve without mutating state
- token-based colour maths: sheet club vars read paper/on-paper tokens at
  render time; no hard-coded paper rgb
- the Match Sheet reads `vm.club.presentation.color` (resolved once by the
  adapter), with a `color-mix` fallback before the OKLCH stripe clamp
- XI eligibility thresholds are engine reads (`GCC_RATINGS.xiRules`,
  `GCC8.read.xiProblem`, profile); adapters omit threshold advisories when
  no engine read is available instead of inventing cutoffs
- PR #20 carry-overs: crest diagonal overlay softened (Rajasthan ink clears
  4.5:1), one neutral club base token, `--gcc-club-accent-safe` clamp token
  for stage accents, sheet type/tracking tokenised

## Known constraints

- The engine is a minified bundle; shell/nav markup is reachable only via
  global CSS and build-time string replacements with exact-match asserts.
  Anything unreachable that way is documented here with evidence, not hacked.
- Shadow-root screens receive tokens by injection at build time; global
  screens receive the same token file in a `<style>` block. One file, two
  delivery paths, identical values.
- Tailwind (Stitch layout utilities) is scanned across **all** adapter
  sources at build time; colour comes from tokens, never Tailwind palette
  classes or remap overrides.

## Acceptance checklist (per screen)

- [ ] Surfaces differ by at most one step; single border per region.
- [ ] No screen-local colour values; semantic tokens only.
- [ ] Focus ring: dark band ≥3:1 vs paper, gold band ≥3:1 vs indigo, at 1280/390/320, incl. paper-rail controls; ring not clipped.
- [ ] Disabled states use the disabled token, contrast-checked.
- [ ] All-club contrast sweep ≥4.5:1 for club-coloured text/CTA.
- [ ] 1280/1024/768/390/320: no horizontal overflow, targets ≥44px.
- [ ] Reduced-motion: transitions removed.
- [ ] Dialogs scoped by `data-dialog`; neighbouring dialogs unaffected.
- [ ] Screenshots (desktop/320/dialog/hover) reviewed before merge.

### Live + hub density (v10.38)

Full worm collapsed by default; sparkline of recorded over totals above
the fold, Show/Hide Worm toggle with `aria-expanded`. Season Hub rail:
Manager Brief / Next Fixtures / Recent Results / Ladder Mini from recorded
state only (`hubBrief`), no duplicated headings or latest-result repeats.
Mobile live compact at 320/390 with no overlap; hub metric strip one row.

## v10.39 secondary screens
One Selector's Sheet table language (rank, tabular-nums, sticky header,
top-four cut), canonical rating tiers elite/good/fair/low — gold stays
CTA/silverware only. Empty states are designed, never bare grids.

## v10.40 QA + accessibility
Bowling cover (20 legal overs, ≥5 options) and recognised keeper
(keeping ≥65) enforced in engine, with emergency routes when the
available squad itself cannot comply (injury softlock guard),
`xiProblem`. One tier scale 90/80/65 and one naming scheme: engine
`elite/strong/sound/weak` maps 1:1 to UI `elite/good/fair/low`; no
letter tiers. One form vocabulary
(In form / Finding rhythm / Steady / Quiet spell / Searching for form).
Skip link, heading guarantee, two-colour focus ring (3px dark outline at
0 offset + 5px gold halo — Colour roles; mirrored in the Playing XI
shadow root), 44px table targets, global error banner, save-size
warning, forced-colours. Firefox/WebKit smoke (`qa_1040.py`) and
`remainders_1041.py`'s CSP, icon fallback, focus-ring, shadow-parity and
Hampshire `#f3d400` relative-OKLCH clamp / `color-mix` fallback checks
run across Chromium, Firefox and WebKit; CI installs all three engines
and sets `GCC_REQUIRE_BROWSERS=1` so a missing browser fails the run
instead of skipping.
