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
.bc-card{background:#16233c;border-radius:8px;padding:10px 12px;min-width:0}
.bc .bc-scroll{overflow-x:auto;max-width:100%}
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
.bc button:disabled{opacity:.6;cursor:default}
.bc button.bc-primary{background:#e7a842;border-color:#e7a842;color:#0c151c;font-weight:800}
.bc button:focus-visible,.bc summary:focus-visible,.bc .bc-scroll:focus-visible{outline:3px solid #e7a842;outline-offset:2px}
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
const LABELS = { CONFIRM_CLUB: 'Confirm club', SELECT_CLUB: 'Choose' };
const kebab = (k) => k.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
const words = (t) => (LABELS[t] || String(t).toLowerCase().replace(/_/g, ' ')
  .replace(/\bxi\b/g, 'XI').replace(/^./, (c) => c.toUpperCase()));
/* Contract actions are {type, ...params}; every param becomes a data-attribute. */
const button = (a, label, primary, off, who) => `<button type="button" data-action="${esc(a.type)}"${
  Object.entries(a).filter(([k]) => k !== 'type').map(([k, v]) =>
    ` data-${kebab(k)}="${esc(v)}"`).join('')}${primary ? ' class="bc-primary"' : ''}${
  off ? ' disabled' : ''}${who ? ` aria-label="${esc(`${label} ${who}`)}"` : ''}>${esc(label || words(a.type))}</button>`;
const actions = (vm, skip = []) => {
  const list = (vm.actions || []).filter((a) => !skip.includes(a.type));
  /* Same action type twice: spell out the params so each name is unique. */
  return list.map((a) => button(a, list.filter((b) => b.type === a.type).length > 1
    ? `${words(a.type)}: ${Object.entries(a).filter(([k]) => k !== 'type')
      .map(([k, v]) => `${kebab(k).replace(/-/g, ' ')} ${v ?? 'none'}`).join(', ')}` : null)).join('');
};
const controls = (vm, skip, lead = '') => {
  const a = lead + actions(vm, skip);
  return a ? `<div class="bc-controls" role="group" aria-label="Actions">${a}</div>` : '';
};
const table = (title, cols, rows, wide) => `<div class="bc-card${wide ? ' bc-wide' : ''}">
  <h3>${esc(title)}</h3>${rows.length ? `<div class="bc-scroll" tabindex="0" role="region" aria-label="${esc(title)} table"><table><thead><tr>${
    cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${
    rows.join('')}</tbody></table></div>` : '<p class="bc-note">Nothing to show yet.</p>'}</div>`;
const row = (cells, user) =>
  `<tr${user ? ' class="bc-user"' : ''}>${cells.map((c) => `<td>${c}</td>`).join('')}</tr>`;
const alert = (t) => (t ? `<div class="bc-alert" role="alert">${esc(t)}</div>` : '');

/* Batch A */
const good = (t) => (t ? `<div class="bc-good">${esc(t)}</div>` : '');
const note = (t) => (t ? `<p class="bc-note">${esc(t)}</p>` : '');
const grid = (inner) => `<div class="bc-grid">${inner}</div>`;
function renderHub(vm = {}) {
  const n = vm.nextMatch;
  const ladder = (vm.standings || []).map((r) => row([val(r.position), club(r.club),
    val(r.played), val(r.won), val(r.lost), val(r.nrr), val(r.points),
    r.qualified ? 'Qualified' : '—'], r.club?.isUser));
  const fixtures = (vm.fixtures || []).map((f) => row([val(f.round),
    `${club(f.homeClub)} v ${club(f.awayClub)}`, val(f.ground), val(f.resultText || f.status)]));
  const bat = (vm.battingStats || []).map((p) => row([val(p.name), val(p.clubShortName), val(p.runs)]));
  const bowl = (vm.bowlingStats || []).map((p) => row([val(p.name), val(p.clubShortName), val(p.wickets)]));
  return shell('Season hub', `${head('Season Hub', vm.year && `${vm.year} · Round ${vm.currentRound} of ${vm.totalRounds}`)}
    ${n ? good(`Next: round ${n.round} v ${n.opponent?.shortName} (${n.homeAway}) at ${n.ground}${
      n.xiBlockingReason ? ` — ${n.xiBlockingReason}` : ''}`) : ''}
    ${grid(table('Ladder', ['#', 'Club', 'P', 'W', 'L', 'NRR', 'Pts', ''], ladder, true)
      + table('Fixtures', ['Rd', 'Match', 'Ground', 'Result'], fixtures)
      + table('Batting', ['Player', 'Club', 'Runs'], bat)
      + table('Bowling', ['Player', 'Club', 'Wkts'], bowl))}${controls(vm)}`);
}
function renderDraft(vm = {}) {
  const pool = (vm.pool || []).map((p) => row([val(p.name), val(p.role), val(p.ovr), val(p.age),
    val(p.battingStyle), val(p.bowlingStyle),
    vm.canUserPick ? button({ type: 'DRAFT_PLAYER', playerId: p.playerId }, 'Draft', false, false, p.name) : '']));
  const board = (vm.board || []).map((b) => row([val(b.overall), club(b.club),
    val(b.player?.name), val(b.status)], b.club?.isUser));
  return shell('Draft room', `${head('Draft Room', vm.onTheClock
    ? `Pick ${vm.currentOverallPick} of ${vm.totalPicks} · On the clock: ${vm.onTheClock.shortName}` : '')}
    ${grid(table('Draft pool', ['Player', 'Role', 'OVR', 'Age', 'Bat', 'Bowl', ''], pool, true)
      + table('Board', ['Pick', 'Club', 'Player', 'Status'], board, true))}${controls(vm, ['DRAFT_PLAYER'])}`);
}
function renderSigning(vm = {}) {
  const wire = (vm.filteredWire || []).map((w) => row([val(w.day), val(w.playerName),
    val(w.clubShortName), val(w.status), val(w.headline)]));
  return shell('Signing window', `${head('Signing Window', vm.day != null && `Day ${vm.day} of ${
    vm.totalDays} · ${vm.joinedCount} joined · ${vm.declinedCount} declined`)}
    ${grid(table('Wire', ['Day', 'Player', 'Club', 'Status', 'Headline'], wire, true))}${controls(vm)}`);
}
function renderTrades(vm = {}) {
  const t = vm.trade || {};
  const side = (x = {}) => table(x.clubName || 'Club', ['Asset', 'OVR'], [
    ...[x.playerSlot1Id, x.playerSlot2Id].filter((id) => id != null).map((id) =>
      (x.availablePlayers || []).find((p) => p.id === id)).filter(Boolean)
      .map((p) => row([val(p.label), val(p.ovr)])),
    ...[x.pickRound1Id, x.pickRound2Id].filter((id) => id != null).map((id) =>
      (x.availablePicks || []).find((p) => p.pickId === id)).filter(Boolean)
      .map((p) => row([val(p.label), '—']))]);
  const e = t.evaluation;
  return shell('Trades', `${head('Trades', t.tradesRemaining != null &&
    `${t.tradesRemaining} of ${t.tradesLimit} trades left`)}
    ${e ? (e.severity === 'ok' ? good(e.message) : alert(e.message)) : ''}
    ${grid(side(t.userSide) + side(t.partnerSide))}${note(t.rulesNote)}${controls(vm)}`);
}

/* Batch B */
function renderScorecard(vm = {}) {
  const innings = (vm.innings || []).map((i) => table(
    `${i.teamName} batting — ${i.totalRuns}/${i.wickets} (${i.oversText})`,
    ['Batter', 'Dismissal', 'R', 'B', '4s', '6s'], (i.batting || []).map((b) => row([val(b.name),
      val(b.dismissal), val(b.runs), val(b.balls), val(b.fours), val(b.sixes)])), true)
    + table('Bowling', ['Bowler', 'O', 'M', 'R', 'W', 'Econ'], (i.bowling || []).map((b) => row([
      val(b.name), val(b.overs), val(b.maidens), val(b.runs), val(b.wickets), val(b.economy)])), true)
    + note(i.extrasText && `Extras: ${i.extrasText}`)).join('');
  const so = (vm.superOverRounds || []).map((r) => note(`Super Over ${r.roundNumber}: ${
    r.firstInnings?.shortName} ${r.firstInnings?.totalText}, ${r.secondInnings?.shortName} ${
    r.secondInnings?.totalText}. ${r.outcomeText}`)).join('');
  return shell('Scorecard', `${head(vm.title || 'Scorecard', vm.subtitle)}${good(vm.resultHeadline)}
    ${note(vm.legacyNotice)}${note(vm.potm && `Player of the match: ${vm.potm.name}`)}
    <details open><summary>Full scorecard</summary>${grid(innings ||
      '<p class="bc-note">Scorecard not available yet.</p>')}${so}</details>${controls(vm)}`);
}
function renderResult(vm = {}) {
  const cards = [vm.homeInnings, vm.awayInnings].filter(Boolean).map((i) => row([
    club(i.club), `${val(i.runs)}/${val(i.wickets)}`, val(i.oversText), val(i.runRate)]));
  const pa = vm.primaryAction;
  return shell('Match result', `${head(vm.resultHeadline || 'Match Result',
    [vm.stageLabel, vm.venue].filter(Boolean).join(' · '))}
    ${good(vm.potm && `Player of the match: ${vm.potm.playerName} — ${vm.potm.summaryText}`)}
    ${note(vm.noResultReason)}${grid(table('Innings', ['Club', 'Score', 'Overs', 'RR'], cards, true))}
    ${(vm.superOver || []).map((r) => note(`Super Over ${r.roundNumber}: ${r.outcomeText}`)).join('')}
    ${controls(vm, pa ? [pa.type] : [], pa ? button(pa, vm.continuationLabel, true) : '')}`);
}
function renderFinals(vm = {}) {
  if (vm.status !== 'ready') return shell('Finals', `${head('Finals')}${
    vm.status === 'error' ? alert(vm.errorMessage) : note(vm.status === 'loading' ? 'Loading…' : 'No finals yet.')}`);
  const name = (id) => val(vm.clubsMap?.[id]?.abbreviation || id);
  const bracket = (vm.bracket || []).map((m) => row([m.stage === 'final' ? 'Final' : 'Semi-final',
    `${name(m.homeClubId)} v ${name(m.awayClubId)}`, val(m.venue),
    m.winnerClubId ? `${name(m.winnerClubId)}${m.marginText ? ` ${esc(m.marginText)}` : ''}` : 'To play']));
  const pa = vm.primaryAction;
  return shell('Finals', `${head('Finals', `${vm.year} finals`)}${alert(vm.xiProblem)}
    ${good(vm.championClubId && `Champions: ${vm.clubsMap?.[vm.championClubId]?.name || vm.championClubId}`)}
    ${grid(table('Bracket', ['Stage', 'Match', 'Venue', 'Result'], bracket, true))}
    ${controls(vm, [], pa ? button(pa.action, pa.label, true) : '')}`);
}
function renderOffseason(vm = {}) {
  const retired = (vm.movements?.retired || []).map((r) => row([val(r.name), val(r.role), val(r.age)]));
  const roster = (vm.managedRoster || []).map((p) => row([val(p.name), val(p.role), val(p.ovr),
    p.releaseDisabled ? val(p.releaseDisabledReason)
      : button({ type: 'REQUEST_RELEASE', playerId: p.playerId }, 'Release', false, false, p.name)]));
  return shell('Offseason', `${head('Offseason', vm.phase && `${vm.year} · ${words(vm.phase)}`)}
    ${alert(vm.saveStatus?.message)}
    ${grid(table('Retirements', ['Player', 'Role', 'Age'], retired)
      + table('Squad', ['Player', 'Role', 'OVR', ''], roster))}${controls(vm, ['REQUEST_RELEASE'])}`);
}
function renderDossier(vm = {}) {
  const p = vm.identity || {};
  const ratings = (vm.skills || []).map((r) => {
    const pct = Number.isFinite(r.value) ? Math.max(0, Math.min(100, r.value)) : null;
    return row([val(r.label), pct == null ? '—' :
      `<div class="bc-bar" role="img" aria-label="${esc(r.label)} ${pct} of 100"><i style="width:${pct}%"></i></div>`,
      val(pct)]);
  });
  const pa = vm.primaryFooterAction;
  return shell('Player dossier', `${head(p.name || 'Player Dossier',
    [p.role, p.clubShortName, p.age != null ? `Age ${p.age}` : null].filter(Boolean).join(' · '))}
    ${alert(p.injuryLabel)}${grid(table('Ratings', ['Skill', '', 'Value'], ratings, true))}
    ${controls(vm, pa ? [pa.type] : [], pa ? button(pa, vm.primaryFooterLabel, true) : '')}`);
}
function renderLegacy(vm = {}) {
  const v = vm.verdict || {};
  const honours = (vm.clubHonours || []).map((h) => row([val(h.rank), val(h.shortName),
    val(h.titles), val(h.wins)], h.isUser));
  const leaders = [vm.leadingRunScorer, vm.leadingWicketTaker].filter(Boolean).map((l) => row([
    val(l.name), val(l.clubShortName), val(l.valueText), val(l.subtitle)]));
  return shell('Career legacy', `${head('Career Legacy', v.tierBand)}
    ${good(v.headline && `${v.headline} — ${v.managerScore}/${v.maxScore}`)}${note(v.narrative)}
    ${grid(table('Club honours', ['#', 'Club', 'Titles', 'Wins'], honours)
      + table('Leaders', ['Player', 'Club', 'Value', ''], leaders))}${controls(vm)}`);
}
function renderTitle(vm = {}) {
  const i = vm.saveInfo || {};
  return shell('Title', `${head(vm.title || 'Global Champions Cricket', vm.subtitle)}
    ${good(i.saved && [i.clubName, i.seasonLabel, i.resumeNote].filter(Boolean).join(' · '))}
    ${alert(vm.storageWarning)}<div class="bc-controls">${(vm.actions || []).map((a) => button(a, null,
      a.type === vm.primaryCta, a.type === 'CONTINUE_CAREER' && vm.continueDisabled)).join('')}</div>`);
}
function renderChooseClub(vm = {}) {
  const clubs = (vm.clubs || []).map((c) => row([val(c.clubName), val(c.shortName), val(c.ground),
    val(c.traitPill), button({ type: 'SELECT_CLUB', clubId: c.clubId }, 'Choose', false, false, c.clubName)],
    c.clubId === vm.selectedClubId));
  return shell('Choose club', `${head('Choose Your Club')}
    ${grid(table('Clubs', ['Club', 'Short', 'Ground', 'Trait', ''], clubs, true))}${controls(vm, ['SELECT_CLUB'])}`);
}

module.exports = {
  BROADCAST_SCREENS_CSS: CSS, renderHub, renderDraft, renderSigning, renderTrades,
  renderScorecard, renderResult, renderFinals, renderOffseason, renderDossier,
  renderLegacy, renderTitle, renderChooseClub,
};
