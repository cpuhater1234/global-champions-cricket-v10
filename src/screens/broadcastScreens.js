/* Phase 6 broadcast rollout: pure source renderers for remaining
   screens, following src/matchday/broadcast.js pattern. No globals,
   no engine rules, no storage, no invented stats: absent/null fields
   render an em dash or nothing. Host supplies read-only view-models
   (contracts/*ViewModel.ts shapes, tolerant of missing fields) and
   named actions; controls emit data-action for GameHost dispatch. */
'use strict';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g,
  (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const val = (v) => (v == null || v === '' ? '—' : esc(v));
const club = (c) => esc(c?.shortName || c?.abbreviation || c?.abbr || c?.name || c || '—');

const CSS = `
.bc{font:14px/1.45 system-ui,sans-serif;color:#f3efe5;background:#101a2e;
  border-radius:12px;padding:12px;max-width:100%;box-sizing:border-box}
.bc *{box-sizing:border-box}
.bc-head{background:#0c151c;border-bottom:3px solid #3ec6e0;padding:10px 12px;border-radius:8px}
.bc-head h2{margin:0;font-size:20px;letter-spacing:.02em}
.bc-sub{font-size:12px;color:#c9d6e4;margin-top:2px}
.bc-grid{display:grid;grid-template-columns:1fr;gap:10px;margin-top:10px}
@media(min-width:700px){.bc-grid{grid-template-columns:1fr 1fr}.bc-wide{grid-column:1/-1}}
.bc-card{background:#16233c;border-radius:8px;padding:10px 12px;min-width:0;overflow-x:auto}
.bc-card h3{margin:0 0 6px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#9fd8ea}
.bc table{width:100%;border-collapse:collapse;font-size:13px}
.bc th{background:#0c151c;color:#f3efe5;text-align:left;padding:5px 6px;font-size:11px;white-space:nowrap}
.bc td{padding:5px 6px;font-variant-numeric:tabular-nums;vertical-align:top}
.bc tr.bc-user td{background:#24365a;font-weight:700}
.bc .bc-note{font-size:12px;color:#c9d6e4}
.bc .bc-alert{margin-top:10px;padding:10px 12px;border-radius:8px;font-weight:700;
  background:#3a1020;color:#ffe3e8;border-left:5px solid #c75649}
.bc .bc-good{margin-top:10px;padding:10px 12px;border-radius:8px;
  background:#0d2b1d;color:#eafff2;border-left:5px solid #3ec6e0}
.bc-controls{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.bc button{min-width:44px;min-height:44px;padding:8px 14px;border-radius:8px;
  border:1px solid #3ec6e0;background:#16233c;color:#f3efe5;font-size:14px;cursor:pointer}
.bc button.bc-primary{background:#e7a842;border-color:#e7a842;color:#0c151c;font-weight:800}
.bc button:focus-visible,.bc summary:focus-visible{outline:3px solid #e7a842;outline-offset:2px}
.bc .bc-pill{display:inline-block;padding:2px 8px;border-radius:10px;background:#24365a;
  color:#f3efe5;font-size:11px;font-weight:700}
.bc .bc-bar{height:10px;border-radius:5px;background:#0c151c;min-width:60px}
.bc .bc-bar i{display:block;height:10px;border-radius:5px;background:#3ec6e0}
.bc details{margin-top:10px}.bc summary{min-height:44px;cursor:pointer;font-weight:700;padding:10px 0}
@media (prefers-reduced-motion:reduce){.bc *{animation:none!important;transition:none!important}}`;

const head = (title, sub) => `<div class="bc-head"><h2>${esc(title)}</h2>${
  sub ? `<div class="bc-sub">${esc(sub)}</div>` : ''}</div>`;
const shell = (label, inner) =>
  `<section class="bc" aria-label="${esc(label)}">${inner}</section>`;
const actions = (vm) => (vm.actions || []).map((a) =>
  `<button type="button" data-action="${esc(a.type)}"${
    a.playerId != null ? ` data-player-id="${esc(a.playerId)}"` : ''}${
    a.clubId != null ? ` data-club-id="${esc(a.clubId)}"` : ''}${
    a.matchId != null ? ` data-match-id="${esc(a.matchId)}"` : ''}${
    a.primary ? ' class="bc-primary"' : ''}>${esc(a.label || a.type)}</button>`).join('');
const controls = (vm) => {
  const a = actions(vm);
  return a ? `<div class="bc-controls" role="group" aria-label="Actions">${a}</div>` : '';
};
const table = (title, cols, rows, wide) => `<div class="bc-card${wide ? ' bc-wide' : ''}">
  <h3>${esc(title)}</h3>${rows.length ? `<table><thead><tr>${
    cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${
    rows.join('')}</tbody></table>` : '<p class="bc-note">Nothing to show yet.</p>'}</div>`;
const row = (cells, user) =>
  `<tr${user ? ' class="bc-user"' : ''}>${cells.map((c) => `<td>${c}</td>`).join('')}</tr>`;
const alert = (t) => (t ? `<div class="bc-alert" role="alert">${esc(t)}</div>` : '');

/* Batch A */
function renderHub(vm = {}) {
  const ladder = (vm.ladder || []).map((r) => row([
    val(r.position), club(r.club), val(r.played), val(r.won), val(r.lost),
    val(r.nrr), val(r.points),
    r.qualified == null ? '—' : r.qualified ? 'Qualified' : '—',
  ], r.club?.isUser));
  const fixtures = (vm.fixtures || []).map((f) => row([
    val(f.round), `${club(f.homeClub)} v ${club(f.awayClub)}`, val(f.ground),
    val(f.resultText || f.status)]));
  const leaders = (vm.leaders || []).map((l) => row([
    val(l.rank), val(l.name), val(l.clubShortName), val(l.valueText ?? l.runs ?? l.wickets)]));
  const next = vm.nextMatch ? `<div class="bc-good">Next: round ${val(vm.nextMatch.round)} v ${
    club(vm.nextMatch.opponent)} (${val(vm.nextMatch.homeAway)}) at ${val(vm.nextMatch.ground)}${
    vm.nextMatch.xiReady === false && vm.nextMatch.xiBlockingReason
      ? ` — ${esc(vm.nextMatch.xiBlockingReason)}` : ''}</div>` : '';
  return shell('Season hub', `${head(vm.title || 'Season Hub', vm.subtitle)}${next}
    <div class="bc-grid">${table('Ladder', ['#', 'Club', 'P', 'W', 'L', 'NRR', 'Pts', ''], ladder, true)}
    ${table('Fixtures', ['Rd', 'Match', 'Ground', 'Result'], fixtures)}
    ${table('Leaders', ['#', 'Player', 'Club', 'Value'], leaders)}</div>${controls(vm)}`);
}

function playerRows(players, actionType) {
  return (players || []).map((p) => row([
    val(p.name), val(p.role), val(p.ovr), val(p.age),
    val(p.battingStyle), val(p.bowlingStyle),
    actionType ? `<button type="button" data-action="${esc(actionType)}" data-player-id="${esc(p.playerId)}">Select</button>` : '',
  ]));
}
function renderDraft(vm = {}) {
  const board = (vm.board || vm.selections || []).map((b) => row([
    val(b.overall), club(b.club), val(b.player?.name), val(b.status)]));
  return shell('Draft room', `${head(vm.title || 'Draft Room',
    vm.onTheClock ? `On the clock: ${vm.onTheClock}` : vm.subtitle)}${alert(vm.alert)}
    <div class="bc-grid">${table('Draft pool', ['Player', 'Role', 'OVR', 'Age', 'Bat', 'Bowl', ''],
      playerRows(vm.pool, vm.poolAction), true)}
    ${table('Board', ['Pick', 'Club', 'Player', 'Status'], board, true)}</div>${controls(vm)}`);
}
function renderSigning(vm = {}) {
  return shell('Signing window', `${head(vm.title || 'Signing Window', vm.subtitle)}${alert(vm.alert)}
    <div class="bc-grid">${table('Available players', ['Player', 'Role', 'OVR', 'Age', 'Bat', 'Bowl', ''],
      playerRows(vm.players || vm.pool, vm.playerAction), true)}</div>
    ${vm.budgetText ? `<p class="bc-note">${esc(vm.budgetText)}</p>` : ''}${controls(vm)}`);
}
function renderTrades(vm = {}) {
  const offers = (vm.offers || []).map((o) => row([
    val(o.fromClub ? club(o.fromClub) : o.from), val(o.giveText), val(o.getText),
    val(o.status),
    o.action ? `<button type="button" data-action="${esc(o.action)}" data-offer-id="${esc(o.id)}">Review</button>` : '',
  ]));
  return shell('Trades', `${head(vm.title || 'Trades', vm.subtitle)}${alert(vm.alert)}
    <div class="bc-grid">${table('Offers', ['From', 'You give', 'You get', 'Status', ''], offers, true)}
    </div>${vm.allowanceText ? `<p class="bc-note">${esc(vm.allowanceText)}</p>` : ''}${controls(vm)}`);
}

/* Batch B */
function renderScorecard(vm = {}) {
  const innings = (vm.innings || []).map((inn) => {
    const bat = (inn.batting || []).map((b) => row([
      val(b.name), val(b.dismissal), val(b.runs), val(b.balls), val(b.fours), val(b.sixes)]));
    const bowl = (inn.bowling || []).map((b) => row([
      val(b.name), val(b.oversText ?? b.overs), val(b.maidens), val(b.runs),
      val(b.wickets), val(b.economy)]));
    return `${table(`${club(inn.club)} batting${inn.totalText ? ` — ${inn.totalText}` : ''}`,
      ['Batter', 'Dismissal', 'R', 'B', '4s', '6s'], bat, true)}
      ${table('Bowling', ['Bowler', 'O', 'M', 'R', 'W', 'Econ'], bowl, true)}`;
  }).join('');
  return shell('Scorecard', `${head(vm.title || 'Scorecard', vm.subtitle)}
    <details open><summary>Full scorecard</summary><div class="bc-grid">${innings ||
      '<p class="bc-note">Scorecard not available yet.</p>'}</div></details>${controls(vm)}`);
}
function renderResult(vm = {}) {
  const cards = (vm.innings || []).map((i) => row([
    club(i.club), `${val(i.runs)}/${val(i.wickets)}`, val(i.oversText), val(i.runRate)]));
  return shell('Match result', `${head(vm.headline || vm.title || 'Match Result', vm.subtitle)}
    ${vm.potm ? `<div class="bc-good">Player of the match: ${esc(vm.potm)}</div>` : ''}
    <div class="bc-grid">${table('Innings', ['Club', 'Score', 'Overs', 'RR'], cards, true)}</div>
    ${vm.ladderImpact ? `<p class="bc-note">${esc(vm.ladderImpact)}</p>` : ''}${controls(vm)}`);
}
function renderFinals(vm = {}) {
  const bracket = (vm.bracket || []).map((m) => row([
    val(m.stage), `${club(m.homeClub || m.homeClubId)} v ${club(m.awayClub || m.awayClubId)}`,
    val(m.venue), val(m.resultText || (m.winnerClubId ? `Winner: ${m.winnerClubId}` : 'To play'))]));
  return shell('Finals', `${head(vm.title || 'Finals', vm.subtitle)}${alert(vm.xiProblem)}
    ${vm.championText ? `<div class="bc-good">${esc(vm.championText)}</div>` : ''}
    <div class="bc-grid">${table('Bracket', ['Stage', 'Match', 'Venue', 'Result'], bracket, true)}
    </div>${controls(vm)}`);
}
function renderOffseason(vm = {}) {
  const retired = (vm.retirements || vm.retired || []).map((r) => row([
    val(r.name), val(r.clubShortName), val(r.summaryText || r.careerText)]));
  const market = playerRows(vm.market || vm.players, vm.playerAction);
  return shell('Offseason', `${head(vm.title || 'Offseason',
    vm.phase ? `Phase: ${vm.phase}` : vm.subtitle)}${alert(vm.alert)}
    <div class="bc-grid">${table('Retirements', ['Player', 'Club', 'Career'], retired)}
    ${table('Market', ['Player', 'Role', 'OVR', 'Age', 'Bat', 'Bowl', ''], market)}</div>${controls(vm)}`);
}
function renderDossier(vm = {}) {
  const p = vm.player || vm;
  const ratings = (vm.ratings || []).map((r) => {
    const n = r.value == null || r.value === '' ? NaN : Number(r.value);
    const pct = Number.isFinite(n) ? Math.max(0, Math.min(100, n)) : null;
    return row([val(r.label), pct == null ? '—' :
      `<div class="bc-bar" role="img" aria-label="${esc(r.label)} ${pct} of 100"><i style="width:${pct}%"></i></div>`,
      pct == null ? '—' : pct]);
  });
  return shell('Player dossier', `${head(p.name || 'Player Dossier',
    [p.role, p.clubShortName, p.age != null ? `Age ${p.age}` : null].filter(Boolean).join(' · '))}
    ${vm.keeperText ? `<p><span class="bc-pill">${esc(vm.keeperText)}</span></p>` : ''}
    <div class="bc-grid">${table('Ratings', ['Skill', '', 'Value'], ratings, true)}</div>
    ${vm.summaryText ? `<p class="bc-note">${esc(vm.summaryText)}</p>` : ''}${controls(vm)}`);
}
function renderLegacy(vm = {}) {
  const honours = (vm.honours || vm.seasons || []).map((h) => row([
    val(h.year), val(h.clubShortName || h.club), val(h.resultText || h.finishText)]));
  const leaders = (vm.leaders || []).map((l) => row([
    val(l.name), val(l.clubShortName), val(l.valueText), val(l.subtitle)]));
  return shell('Career legacy', `${head(vm.title || 'Career Legacy',
    vm.tierBand || vm.subtitle)}
    <div class="bc-grid">${table('Seasons', ['Year', 'Club', 'Finish'], honours)}
    ${table('Legacy leaders', ['Player', 'Club', 'Value', ''], leaders)}</div>${controls(vm)}`);
}
function renderTitle(vm = {}) {
  return shell('Title', `${head(vm.title || 'Global Champions Cricket', vm.subtitle)}
    ${vm.saveSummary ? `<div class="bc-good">${esc(vm.saveSummary)}</div>` : ''}
    <details><summary>How to play</summary><p class="bc-note">${
      esc(vm.howToPlay || 'Draft a squad, pick your XI, and chase the title season after season.')}</p></details>
    ${controls(vm)}`);
}
function renderChooseClub(vm = {}) {
  const clubs = (vm.clubs || []).map((c) => row([
    val(c.clubName || c.name), val(c.shortName), val(c.ground), val(c.traitPill || c.trait),
    `<button type="button" data-action="${esc(vm.clubAction || 'CHOOSE_CLUB')}" data-club-id="${esc(c.clubId ?? c.id)}">Choose</button>`,
  ]));
  return shell('Choose club', `${head(vm.title || 'Choose Your Club', vm.subtitle)}
    <div class="bc-grid">${table('Clubs', ['Club', 'Short', 'Ground', 'Trait', ''], clubs, true)}
    </div>${controls(vm)}`);
}

module.exports = {
  BROADCAST_SCREENS_CSS: CSS, renderHub, renderDraft, renderSigning, renderTrades,
  renderScorecard, renderResult, renderFinals, renderOffseason, renderDossier,
  renderLegacy, renderTitle, renderChooseClub,
};
