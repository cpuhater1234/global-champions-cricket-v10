"""Phase 4 keeper wiring gate (#68): 4 states x 10 surfaces matrix,
pillText/keeperLabel, old-save normalisation, and Playwright visual
gates at 320/390/1280 (overflow, pageerror, font floor, tap target,
computed contrast, focus ring, reduced-motion CSS). Synthetic only.
Frozen 10.55 playable untouched; this wires the source model that
rebuild screens consume."""
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NODE = r"""
const assert = require('assert');
const root = process.argv[1];
const api = require(root + '/src/keeperState.js');
assert.strictEqual(api.SURFACE_KEYS.length, 10, 'exactly 10 surfaces');

const NAT = { name: 'Adam Gilchrist', keeping: 92 };
const EMG = { name: 'Brett Lee', keeping: 11 };
const inputs = {
  natural: { naturalKeeper: NAT, emergencyKeeper: null, recognisedKeeper: true },
  emergency: { naturalKeeper: null, emergencyKeeper: EMG, recognisedKeeper: false },
  none: { naturalKeeper: null, emergencyKeeper: null, recognisedKeeper: false },
  unknown: { naturalKeeper: null, emergencyKeeper: null, recognisedKeeper: null },
};
const expected = {
  natural: {
    pillText: 'WK: Adam Gilchrist', keeperLabel: 'WK in XI', rowTag: true,
    surfaces: {
      pill: 'WK: Adam Gilchrist', rowTag: 'WK',
      rail: 'Adam Gilchrist · WK in XI', teamRoomOpenQ: '', advisory: '',
      balance: 'Adam Gilchrist keeps.', legacyBrief: 'Keeper Covered',
      dossier: 'WK rating 92/100', storyFixture: 'Adam Gilchrist keeps wicket.',
      adapter: 'natural: WK in XI',
    },
  },
  emergency: {
    pillText: 'Emergency WK: Brett Lee',
    keeperLabel: 'Emergency WK · WK rating 11/100', rowTag: false,
    surfaces: {
      pill: 'Emergency WK: Brett Lee', rowTag: '',
      rail: 'Brett Lee · Emergency WK · WK rating 11/100',
      teamRoomOpenQ: 'No specialist keeper in the squad. Brett Lee takes the gloves (WK rating 11/100).',
      advisory: 'No specialist wicketkeeper. Brett Lee keeps as emergency WK (WK rating 11/100). The match can proceed.',
      balance: 'Brett Lee is emergency WK.',
      legacyBrief: 'Keeper Emergency cover',
      dossier: 'Emergency WK · WK rating 11/100',
      storyFixture: 'Emergency WK: Brett Lee takes the gloves (WK rating 11/100).',
      adapter: 'emergency: Emergency WK · WK rating 11/100',
    },
  },
  none: {
    pillText: 'No keeper', keeperLabel: 'No keeper', rowTag: false,
    surfaces: {
      pill: 'No keeper', rowTag: '', rail: 'No keeper',
      teamRoomOpenQ: 'No recognised wicketkeeper in XI.',
      advisory: 'No recognised wicketkeeper in XI.',
      balance: 'No wicketkeeper in the XI.', legacyBrief: 'Keeper Needed',
      dossier: 'Not a wicketkeeper', storyFixture: 'No keeper available.',
      adapter: 'none: No keeper',
    },
  },
  unknown: {
    pillText: 'Keeper unavailable',
    keeperLabel: 'Keeper check unavailable', rowTag: false,
    surfaces: {
      pill: 'Keeper unavailable', rowTag: '',
      rail: 'Keeper check unavailable',
      teamRoomOpenQ: 'Keeper check unavailable.',
      advisory: 'Keeper check unavailable.',
      balance: 'Keeper check unavailable.',
      legacyBrief: 'Keeper Unavailable',
      dossier: 'Keeper check unavailable',
      storyFixture: 'Keeper check unavailable.',
      adapter: 'unknown: Keeper check unavailable',
    },
  },
};

let cells = 0;
for (const [state, input] of Object.entries(inputs)) {
  const got = api.keeperSurfaces(input);
  const want = expected[state];
  assert.strictEqual(got.state, state);
  assert.strictEqual(got.pillText, want.pillText, state + ' pillText');
  assert.strictEqual(got.keeperLabel, want.keeperLabel, state + ' keeperLabel');
  assert.strictEqual(got.rowTag, want.rowTag, state + ' rowTag');
  assert.strictEqual(got.ariaLiveText, want.pillText, state + ' aria-live mirrors pill');
  assert.deepStrictEqual(Object.keys(got.surfaces), api.SURFACE_KEYS);
  for (const key of api.SURFACE_KEYS) {
    assert.strictEqual(got.surfaces[key], want.surfaces[key],
      `${state}.${key}: ${JSON.stringify(got.surfaces[key])}`);
    cells += 1;
    if (state !== 'natural') {
      const text = got.surfaces[key];
      assert(!/(^|\s)WK:/.test(text.replace('Emergency WK:', '')),
        `${state}.${key} implies recognised keeper: ${text}`);
      assert(!text.includes('Covered'), `${state}.${key} Covered leak`);
      assert(text !== 'WK', `${state}.${key} bare WK tag leak`);
    }
  }
}
assert.strictEqual(cells, 40, '4x10 matrix');

// Old saves / legacy shapes / crafted input.
const legacy = api.keeperSurfaces({ xiKeeper: NAT, emergency: null, recognised: true });
assert.strictEqual(legacy.state, 'natural');
assert.strictEqual(api.keeperSurfaces({}).state, 'unknown', 'empty old save');
assert.strictEqual(api.keeperSurfaces(null).state, 'unknown');
assert.strictEqual(api.keeperSurfaces(
  { naturalKeeper: null, emergencyKeeper: null, recognisedKeeper: true }).state,
  'unknown', 'contradictory recognised=true, no keeper');
for (const bad of ['false', 0, 1, 'true', undefined]) {
  assert.strictEqual(api.keeperSurfaces(
    { recognisedKeeper: bad }).state, 'unknown',
    'non-boolean recognisedKeeper ' + JSON.stringify(bad));
}
const noRating = api.keeperSurfaces(
  { emergencyKeeper: { name: 'Brett Lee' }, recognisedKeeper: false });
assert.strictEqual(noRating.state, 'emergency');
assert.strictEqual(noRating.keeperLabel,
  'Emergency WK · WK rating unavailable', 'missing keeping not invented');
assert(noRating.surfaces.dossier.includes('WK rating unavailable'));
const stringRating = api.keeperSurfaces(
  { emergencyKeeper: { name: 'Brett Lee', keeping: '11' }, recognisedKeeper: false });
assert.strictEqual(stringRating.keeperLabel, 'Emergency WK · WK rating 11/100');
for (const bad of [101, -1, 'abc', NaN, false, true, [], {}, ' ']) {
  assert.strictEqual(api.normalizeKeeping(bad), null,
    'reject keeping ' + String(bad));
}
assert.strictEqual(api.keeperSurfaces(
  { naturalKeeper: { keeping: 92 }, recognisedKeeper: false }).state, 'none',
  'nameless keeper object ignored');
assert.strictEqual(api.keeperSurfaces(
  { naturalKeeper: NAT, recognisedKeeper: false }).state, 'natural',
  'keeper object wins over stale flag');

// Renderer: escaping + state attribute, no bare WK tag when emergency.
const emgHtml = api.renderKeeperSurfaces(inputs.emergency);
assert(emgHtml.includes('data-keeper-state="emergency"'));
assert(emgHtml.includes('Emergency WK: Brett Lee'));
assert(!emgHtml.includes('aria-label="Wicketkeeper"'), 'emergency WK tag leak');
const natHtml = api.renderKeeperSurfaces(inputs.natural);
assert(natHtml.includes('aria-label="Wicketkeeper"'));
const evil = api.renderKeeperSurfaces(
  { naturalKeeper: { name: 'A. <script>', keeping: 92 }, recognisedKeeper: true });
assert(!evil.includes('<script>') && evil.includes('&lt;script&gt;'), 'unescaped name');
assert(api.KEEPER_CSS.includes('prefers-reduced-motion'));

console.log(JSON.stringify({
  matrix: cells,
  html: Object.fromEntries(Object.entries(inputs).map(
    ([state, input]) => [state, api.renderKeeperSurfaces(input)])),
  css: api.KEEPER_CSS,
}));
"""
out = subprocess.run(["node", "-e", NODE, str(ROOT)],
                     capture_output=True, text=True)
assert out.returncode == 0, out.stderr
data = json.loads(out.stdout)
assert data["matrix"] == 40
print("keeper_surfaces matrix 4x10=40 OK, old-save normalisation OK")

# Visual gates: every state at 320/390/1280.
from importlib.metadata import version

from playwright.sync_api import sync_playwright

assert version("playwright") == "1.55.0", version("playwright")


def contrast(fg, bg):
    def lum(rgb):
        vals = [int(x) / 255 for x in rgb.strip("rgb()").split(",")[:3]]
        vals = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
                for v in vals]
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]
    hi, lo = sorted([lum(fg), lum(bg)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


with tempfile.TemporaryDirectory() as td:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for state, html in data["html"].items():
            page_html = (
                "<!doctype html><meta name=viewport "
                "content='width=device-width,initial-scale=1'>"
                f"<style>body{{margin:0;background:#0c151c}}{data['css']}</style>"
                f"{html}")
            f = Path(td) / f"{state}.html"
            f.write_text(page_html)
            for width in (320, 390, 1280):
                pg = browser.new_page(
                    viewport={"width": width, "height": 900},
                    reduced_motion="reduce")
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("console", lambda m: errs.append(m.text)
                      if m.type == "error" else None)
                pg.goto(f.as_uri())
                m = pg.evaluate("""() => {
                  const d = document.documentElement;
                  const sec = document.querySelector('.kp-surfaces');
                  const btn = document.querySelector('button');
                  const pill = document.querySelector('.kp-pill');
                  const th = document.querySelector('th');
                  const fonts = [...sec.querySelectorAll('*')]
                    .map(x => parseFloat(getComputedStyle(x).fontSize));
                  const cells = [...sec.querySelectorAll('td')]
                    .map(x => parseFloat(getComputedStyle(x).fontSize));
                  return {
                    overflow: d.scrollWidth > d.clientWidth,
                    state: sec.dataset.keeperState,
                    pill: pill.textContent,
                    tag: !!document.querySelector('.kp-tag'),
                    surfaces: document.querySelectorAll('[data-surface]').length,
                    minFont: Math.min(...fonts),
                    minCell: Math.min(...cells),
                    btn: [btn.getBoundingClientRect().width,
                          btn.getBoundingClientRect().height],
                    bodyFg: getComputedStyle(sec).color,
                    bodyBg: getComputedStyle(sec).backgroundColor,
                    headFg: getComputedStyle(th).color,
                    headBg: getComputedStyle(th).backgroundColor,
                  };
                }""")
                assert not errs, (state, width, errs)
                assert not m["overflow"], (state, width, m)
                assert m["state"] == state and m["surfaces"] == 10, m
                assert m["tag"] is (state == "natural"), (state, m)
                assert m["minFont"] >= 11 and m["minCell"] >= 10, m
                assert m["btn"][0] >= 44 and m["btn"][1] >= 44, m
                body_ratio = contrast(m["bodyFg"], m["bodyBg"])
                head_ratio = contrast(m["headFg"], m["headBg"])
                assert body_ratio >= 4.5, (state, width, body_ratio)
                assert head_ratio >= 7, (state, width, head_ratio)
                pg.keyboard.press("Tab")
                focused = pg.evaluate(
                    "document.activeElement.tagName + ':' + "
                    "getComputedStyle(document.activeElement).outlineWidth")
                assert focused == "BUTTON:3px", (state, width, focused)
                print(f"keeper visual {state} {width}px OK overflow=0 "
                      f"minFont={m['minFont']} bodyContrast={body_ratio:.2f} "
                      f"headContrast={head_ratio:.2f} pill={m['pill']!r}")
                pg.close()
        browser.close()
print("keeper_surfaces OK")
