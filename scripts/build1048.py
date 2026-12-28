"""Build 10.48 from 10.47: Bolt visual pass + PR #37 carry-over.

- Accessibility & hit targets:
  - Choose Club cream-paper home-ground blurb -> --gcc-on-paper-muted (6.26:1)
    via aside[class*=_franchiseDetail_] p[class*=_muted_] in shell1048.css
    (dark _franchiseCard_ / _franchiseHead_ muted text untouched at 8.07:1+).
  - Signing Window DECLINED count inline style rewritten from var(--burnt) to
    var(--gcc-alert-on-paper) (#9e331f, 6.21:1) — no !important required.
  - Draft Room 0/15 Squad Balance badge: solve --club-ink with Wn() using
    the club hex (fallback #e7a842) so both light and dark clubs pass AA.
  - Draft Room player-name buttons -> min-height 44px at all widths.
  - Explicit 11px floor on the 6 verified sub-11px shell metadata classes
    (Playing XI shadow-root 10px meta intentionally untouched).
- Playing XI (preserves docs/remainders-10.41 locked advisory):
  - Keep X.read.xiAdvisory() verbatim on the Playing XI rail (uses the engine
    condition: keeper gap OR opts < minBowlingOptions || cover < 20).
  - Skip pushing the redundant adapter keeper line when xiAdvisory() already
    covers the keeper so the XI rail shows one keeper advisory, not two.
  - Restore Next match callout showing GCC8.nextCommitment().
  - Remove literal ' +' suffix from Playing XI Match Sheet KEEPER row.
- Fixture Scorecard right-alignment (reimplemented from closed PR #37).
- Leaves 10.44-10.47, src/styles/shell1044.css, and src/styles/tokens.css
  completely untouched.
"""
from pathlib import Path
import hashlib

ROOT = Path('.')
BASE = ROOT / 'releases/playable/GCC-Unified-10.47.html'
OUT = ROOT / 'releases/playable/GCC-Unified-10.48.html'
s = BASE.read_text(encoding='utf-8')


def rep(a, b, label):
    global s
    assert a and s.count(a) == 1, (label, s.count(a))
    s = s.replace(a, b, 1)


# 1) Signing Window DECLINED count: swap inline var(--burnt) -> var(--gcc-alert-on-paper)
#    so no !important is needed in shell1048.css.
rep(
    'a.jsx("strong",{className:l.statBoxValue,style:{color:"var(--burnt)"},children:c})',
    'a.jsx("strong",{className:l.statBoxValue,style:{color:"var(--gcc-alert-on-paper)"},children:c})',
    'retarget DECLINED inline color to --gcc-alert-on-paper',
)

# 2) Solve --club-ink on the Draft Room Squad Balance [d,"/15"] badge only
#    (Draft Pool, Pick #, and franchise crests already set --club-ink).
rep(
    'style:{"--club":b.colour||b.c||"var(--amber)"},children:[a.jsxs("div",{className:l.detailTop,children:[a.jsxs("span",{className:l.hexMarkDetail,children:[d,"/15"]})',
    'style:{"--club":b.colour||b.c||"var(--amber)","--club-ink":Wn(b.colour||b.c||"#e7a842")},children:[a.jsxs("div",{className:l.detailTop,children:[a.jsxs("span",{className:l.hexMarkDetail,children:[d,"/15"]})',
    'solve --club-ink on Squad Balance 0/15 badge',
)

# 3) Preserve the locked 10.41 engine xiAdvisory() verbatim on the XI rail;
#    skip the redundant adapter keeper warning when engineAdvisory already
#    mentions a keeper. Engine xiAdvisory() already enforces both
#    opts < minBowlingOptions || cover < 20 and keeper presence.
old_advisory = (
    "    if (selectedCount > 0 && recognisedKeeper === false) {\n"
    "      advisoryWarnings.push(emergency\n"
    "        ? `No specialist wicketkeeper. ${emergency.name} keeps (keeping ${emergency.keeping}).`\n"
    "        : 'No recognised wicketkeeper in XI.');\n"
    "    }\n"
    "    const engineAdvisory = (() => { try { return String(X?.read?.xiAdvisory?.() || ''); } catch { return ''; } })();\n"
    "    if (engineAdvisory) advisoryWarnings.push(engineAdvisory);"
)
new_advisory = (
    "    const engineAdvisory = (() => { try { return String(X?.read?.xiAdvisory?.() || ''); } catch { return ''; } })();\n"
    "    if (engineAdvisory) advisoryWarnings.push(engineAdvisory);\n"
    "    if (selectedCount > 0 && recognisedKeeper === false && !/wicketkeeper|keeper/i.test(engineAdvisory)) {\n"
    "      advisoryWarnings.push(emergency\n"
    "        ? `No specialist wicketkeeper. ${emergency.name} keeps (keeping ${emergency.keeping}). The match can proceed.`\n"
    "        : 'No recognised wicketkeeper in XI.');\n"
    "    }"
)
rep(old_advisory, new_advisory, 'dedupe XI keeper advisory while keeping locked 10.41 engineAdvisory')

# 4) Restore Next match callout using GCC8.nextCommitment()
old_next = (
    "    const advisoryTitle = emergency && !problem ? 'Keeper advisory' : 'Next match';\n"
    "    const openQuestion = problem\n"
    "      ? ''\n"
    "      : emergency\n"
    "        ? `No specialist keeper in the squad. ${emergency.name} takes the gloves (keeping ${emergency.keeping}).`\n"
    "        : (teamReturn(state, X) === 'finals' ? '' : (() => { try { return String(X?.nextCommitment?.() || ''); } catch { return ''; } })());"
)
new_next = (
    "    const advisoryTitle = 'Next match';\n"
    "    const openQuestion = problem\n"
    "      ? ''\n"
    "      : (teamReturn(state, X) === 'finals' ? '' : (() => { try { return String(X?.nextCommitment?.() || ''); } catch { return ''; } })());"
)
rep(old_next, new_next, 'restore Next match callout')

# 5) Remove literal ' +' marker on Playing XI Match Sheet KEEPER row
rep(
    '<span>KEEPER</span><strong>${rail.keeperName ? `${esc(rail.keeperName)} +` : esc(rail.keeperLabel || \'No keeper\')}</strong>',
    '<span>KEEPER</span><strong>${rail.keeperName ? esc(rail.keeperName) : esc(rail.keeperLabel || \'No keeper\')}</strong>',
    'remove literal + on keeper row',
)

# 6) Inject shell1048.css immediately before </head>
css = (ROOT / 'src/styles/shell1048.css').read_text(encoding='utf-8')
assert '</style' not in css
rep('</head>', f'<style>{css}</style></head>', 'inject shell1048.css')

# 7) Update build label
rep('Unified 10.47 / Phase 6 slice 3',
    'Unified 10.48 / Bolt visual pass', 'build label')

OUT.write_text(s, encoding='utf-8', newline='\n')
print('Wrote', OUT, OUT.stat().st_size,
      hashlib.sha256(OUT.read_bytes()).hexdigest())
