/* Canonical four-state keeper model + all 10 keeper surfaces (#68).
   Source-only wiring for rebuild screens (Playing XI / Team Room /
   dossier); the frozen 10.55 playable is untouched. One state model
   feeds every surface so they cannot contradict each other: only
   'natural' may imply a recognised keeper (bare WK / Covered).
   'keeping' is a 0-100 rating, always labelled WK rating N/100. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.GCCKeeperState = api;
})(typeof window !== 'undefined' ? window : null, function () {
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* Old saves / crafted input: missing or non-numeric keeping is
     unavailable (null), never invented; out-of-range is rejected. */
  function normalizeKeeping(value) {
    if (value == null || value === '') return null;
    const n = typeof value === 'number' ? value : (typeof value === 'string' && value.trim() !== '' ? Number(value) : NaN);
    if (!Number.isFinite(n) || n < 0 || n > 100) return null;
    return Math.round(n);
  }

  function normalizeKeeper(person) {
    if (!person || typeof person !== 'object') return null;
    const name = typeof person.name === 'string' ? person.name.trim() : '';
    if (!name) return null;
    return { name, keeping: normalizeKeeping(person.keeping) };
  }

  /* Accepts current shape {naturalKeeper, emergencyKeeper,
     recognisedKeeper} and legacy adapter/save shapes {xiKeeper,
     emergency, recognised} with fields possibly missing entirely.
     recognisedKeeper is strict-boolean only: 'false'/0/missing all
     mean the check is unavailable (unknown), never 'none'. */
  function normalizeKeeperInput(raw) {
    const src = raw && typeof raw === 'object' ? raw : {};
    const recognised = src.recognisedKeeper !== undefined
      ? src.recognisedKeeper : src.recognised;
    return {
      naturalKeeper: normalizeKeeper(src.naturalKeeper ?? src.xiKeeper),
      emergencyKeeper: normalizeKeeper(src.emergencyKeeper ?? src.emergency),
      recognisedKeeper: typeof recognised === 'boolean' ? recognised : null,
    };
  }

  function resolveKeeperState(naturalKeeper, emergencyKeeper, recognisedKeeper) {
    if (normalizeKeeper(naturalKeeper)) return 'natural';
    if (normalizeKeeper(emergencyKeeper)) return 'emergency';
    return recognisedKeeper === false ? 'none' : 'unknown';
  }

  function ratingText(keeper) {
    const k = keeper ? normalizeKeeping(keeper.keeping) : null;
    return k == null ? 'WK rating unavailable' : `WK rating ${k}/100`;
  }

  function keeperView(naturalKeeper, emergencyKeeper, recognisedKeeper) {
    const input = normalizeKeeperInput(
      { naturalKeeper, emergencyKeeper, recognisedKeeper });
    const state = resolveKeeperState(
      input.naturalKeeper, input.emergencyKeeper, input.recognisedKeeper);
    if (state === 'natural') {
      return {
        state,
        keeperName: input.naturalKeeper.name,
        keeperLabel: 'WK in XI',
        pillText: `WK: ${input.naturalKeeper.name}`,
        rowTag: true,
      };
    }
    if (state === 'emergency') {
      return {
        state,
        keeperName: input.emergencyKeeper.name,
        keeperLabel: `Emergency WK · ${ratingText(input.emergencyKeeper)}`,
        pillText: `Emergency WK: ${input.emergencyKeeper.name}`,
        rowTag: false,
      };
    }
    if (state === 'unknown') {
      return {
        state,
        keeperName: null,
        keeperLabel: 'Keeper check unavailable',
        pillText: 'Keeper unavailable',
        rowTag: false,
      };
    }
    return {
      state,
      keeperName: null,
      keeperLabel: 'No keeper',
      pillText: 'No keeper',
      rowTag: false,
    };
  }

  /* The 10 surfaces from docs/differential-harness/
     keeper-surfaces-10.55.md, all derived from one keeperView.
     Returns {state, pillText, keeperLabel, rowTag, surfaces:{...}}
     with exactly the 10 surface strings. */
  function keeperSurfaces(rawInput) {
    const input = normalizeKeeperInput(rawInput);
    const view = keeperView(
      input.naturalKeeper, input.emergencyKeeper, input.recognisedKeeper);
    const nat = input.naturalKeeper;
    const emg = input.emergencyKeeper;
    let surfaces;
    if (view.state === 'natural') {
      surfaces = {
        pill: view.pillText,
        rowTag: 'WK',
        rail: `${nat.name} · WK in XI`,
        teamRoomOpenQ: '',
        advisory: '',
        balance: `${nat.name} keeps.`,
        legacyBrief: 'Keeper Covered',
        dossier: ratingText(nat),
        storyFixture: `${nat.name} keeps wicket.`,
        adapter: 'natural: WK in XI',
      };
    } else if (view.state === 'emergency') {
      const rating = ratingText(emg);
      surfaces = {
        pill: view.pillText,
        rowTag: '',
        rail: `${emg.name} · Emergency WK · ${rating}`,
        teamRoomOpenQ:
          `No specialist keeper in the squad. ${emg.name} takes the gloves (${rating}).`,
        advisory:
          `No specialist wicketkeeper. ${emg.name} keeps as emergency WK (${rating}). The match can proceed.`,
        balance: `${emg.name} is emergency WK.`,
        legacyBrief: 'Keeper Emergency cover',
        dossier: `Emergency WK · ${rating}`,
        storyFixture: `Emergency WK: ${emg.name} takes the gloves (${rating}).`,
        adapter: `emergency: Emergency WK · ${rating}`,
      };
    } else if (view.state === 'unknown') {
      surfaces = {
        pill: view.pillText,
        rowTag: '',
        rail: 'Keeper check unavailable',
        teamRoomOpenQ: 'Keeper check unavailable.',
        advisory: 'Keeper check unavailable.',
        balance: 'Keeper check unavailable.',
        legacyBrief: 'Keeper Unavailable',
        dossier: 'Keeper check unavailable',
        storyFixture: 'Keeper check unavailable.',
        adapter: 'unknown: Keeper check unavailable',
      };
    } else {
      surfaces = {
        pill: view.pillText,
        rowTag: '',
        rail: 'No keeper',
        teamRoomOpenQ: 'No recognised wicketkeeper in XI.',
        advisory: 'No recognised wicketkeeper in XI.',
        balance: 'No wicketkeeper in the XI.',
        legacyBrief: 'Keeper Needed',
        dossier: 'Not a wicketkeeper',
        storyFixture: 'No keeper available.',
        adapter: 'none: No keeper',
      };
    }
    return { ...view, ariaLiveText: view.pillText, surfaces };
  }

  const SURFACE_LABELS = [
    ['pill', 'Pill'], ['rowTag', 'XI row tag'], ['rail', 'Match Sheet rail'],
    ['teamRoomOpenQ', 'Team Room'], ['advisory', 'Advisory'],
    ['balance', 'Balance'], ['legacyBrief', 'Selection brief'],
    ['dossier', 'Player dossier'], ['storyFixture', 'Story'],
    ['adapter', 'Adapter'],
  ];

  const KEEPER_CSS = `
.kp-surfaces{font:14px/1.45 system-ui,sans-serif;color:#f3efe5;background:#101a2e;
  border-radius:12px;padding:12px;max-width:100%;box-sizing:border-box}
.kp-surfaces *{box-sizing:border-box}
.kp-surfaces h2{margin:0 0 8px;font-size:17px}
.kp-pill{display:inline-block;background:#0c151c;color:#f3efe5;border:1px solid #3ec6e0;
  border-radius:999px;padding:6px 12px;font-weight:700;font-size:13px}
.kp-tag{display:inline-block;background:#0e6b7d;color:#ffffff;border-radius:4px;
  padding:2px 7px;font-size:11px;font-weight:800;margin-left:8px}
.kp-surfaces table{width:100%;border-collapse:collapse;margin-top:10px;font-size:13px}
.kp-surfaces th{background:#0c151c;color:#f3efe5;text-align:left;padding:6px;font-size:11px}
.kp-surfaces td{padding:6px;overflow-wrap:anywhere}
.kp-surfaces button{min-width:44px;min-height:44px;padding:8px 14px;border-radius:8px;
  border:1px solid #3ec6e0;background:#16233c;color:#f3efe5;font-size:14px;cursor:pointer;margin-top:10px}
.kp-surfaces button:focus-visible{outline:3px solid #e7a842;outline-offset:2px}
@media (prefers-reduced-motion:reduce){.kp-surfaces *{animation:none!important;transition:none!important}}`;

  /* Pure renderer for rebuild screens + visual gate. Empty surfaces
     render an em dash in the table only; the strings stay empty. */
  function renderKeeperSurfaces(rawInput) {
    const result = keeperSurfaces(rawInput);
    const rows = SURFACE_LABELS.map(([key, label]) =>
      `<tr><th scope="row">${label}</th><td data-surface="${key}">${
        esc(result.surfaces[key]) || '—'}</td></tr>`).join('');
    const tag = result.rowTag
      ? '<span class="kp-tag" aria-label="Wicketkeeper">WK</span>' : '';
    return `<section class="kp-surfaces" data-keeper-state="${result.state}"
  aria-label="Wicketkeeper status">
  <h2>Wicketkeeper</h2>
  <span class="kp-pill" aria-live="polite">${esc(result.pillText)}</span>${tag}
  <table><tbody>${rows}</tbody></table>
  <button type="button" data-action="REVIEW_KEEPER">Review keeper</button>
</section>`;
  }

  return {
    resolveKeeperState, keeperView, keeperSurfaces, renderKeeperSurfaces,
    normalizeKeeperInput, normalizeKeeping, ratingText,
    SURFACE_KEYS: SURFACE_LABELS.map(([key]) => key), KEEPER_CSS,
  };
});
