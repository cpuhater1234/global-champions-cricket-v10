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
const clubText = (c) => c?.shortName || c?.abbreviation || c?.abbr || c?.name ||
  (typeof c === 'string' ? c : '') || '—';
const club = (c) => esc(clubText(c));

const CSS = `
.bc{font:14px/1.45 system-ui,sans-serif;color:var(--gcc-paper,#f3efe5);background:#101a2e;
  border-radius:12px;padding:12px;max-width:100%;box-sizing:border-box}
.bc *{box-sizing:border-box}
.bc-head{background:var(--gcc-surface-base,#0c151c);border-bottom:3px solid var(--gcc-accent,#3ec6e0);padding:10px 12px;border-radius:8px}
.bc-head h2{margin:0;font-size:20px;letter-spacing:.02em}
.bc-sub{font-size:12px;color:#c9d6e4;margin-top:2px}
.bc-grid{display:grid;grid-template-columns:1fr;gap:10px;margin-top:10px}
@media(min-width:700px){.bc-grid{grid-template-columns:1fr 1fr}.bc-wide{grid-column:1/-1}}
.bc-card{background:#16233c;border-radius:8px;padding:10px 12px;min-width:0}
.bc .bc-scroll{overflow-x:auto;max-width:100%}
.bc-card h3{margin:0 0 6px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#9fd8ea}
.bc table{width:100%;border-collapse:collapse;font-size:13px}
.bc th{background:var(--gcc-surface-base,#0c151c);color:var(--gcc-paper,#f3efe5);text-align:left;padding:5px 6px;font-size:11px;white-space:nowrap}
.bc td{padding:5px 6px;font-variant-numeric:tabular-nums;vertical-align:top}
.bc tr.bc-user td{background:#24365a;font-weight:700}
.bc .bc-note{font-size:12px;color:#c9d6e4}
.bc .bc-alert{margin-top:10px;padding:10px 12px;border-radius:8px;font-weight:700;
  background:#3a1020;color:#ffe3e8;border-left:5px solid #c75649}
.bc .bc-good{margin-top:10px;padding:10px 12px;border-radius:8px;
  background:#0d2b1d;color:#eafff2;border-left:5px solid var(--gcc-accent,#3ec6e0)}
.bc-controls{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.bc button{min-width:44px;min-height:44px;padding:8px 14px;border-radius:8px;
  border:1px solid var(--gcc-accent,#3ec6e0);background:#16233c;color:var(--gcc-paper,#f3efe5);font-size:14px;cursor:pointer}
.bc button:disabled{opacity:.6;cursor:default}
.bc button.bc-primary{background:#e7a842;border-color:#e7a842;color:var(--gcc-surface-base,#0c151c);font-weight:800}
.bc button:focus-visible,.bc summary:focus-visible,.bc .bc-scroll:focus-visible{outline:3px solid #e7a842;outline-offset:2px}
.bc .bc-pill{display:inline-block;padding:2px 8px;border-radius:10px;background:#24365a;
  color:var(--gcc-paper,#f3efe5);font-size:11px;font-weight:700}
.bc .bc-bar{height:10px;border-radius:5px;background:var(--gcc-surface-base,#0c151c);min-width:60px}
.bc .bc-bar i{display:block;height:10px;border-radius:5px;background:var(--gcc-accent,#3ec6e0)}
.bc details{margin-top:10px}.bc summary{min-height:44px;cursor:pointer;font-weight:700;padding:10px 0}
.bc .bc-row-actions{display:flex;flex-wrap:wrap;gap:4px;align-items:center}
.bc .bc-row-actions button{padding:6px 6px}
@media(max-width:480px){.bc th{white-space:normal}.bc th,.bc td{padding:4px 3px;overflow-wrap:anywhere}}
@media (prefers-reduced-motion:reduce){.bc *{animation:none!important;transition:none!important}}`;

const head = (title, sub) => `<div class="bc-head"><h2>${esc(title)}</h2>${
  sub ? `<div class="bc-sub">${esc(sub)}</div>` : ''}</div>`;
const shell = (label, inner) =>
  `<section class="bc" aria-label="${esc(label)}">${inner}</section>`;
const LABELS = { CONFIRM_CLUB: 'Confirm club', SELECT_CLUB: 'Choose' };
const kebab = (k) => k.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
const words = (t) => (LABELS[t] || String(t).toLowerCase().replace(/_/g, ' ')
  .replace(/\bxi\b/g, 'XI').replace(/^./, (c) => c.toUpperCase()));
/* Contract actions are {type, ...params}; every param becomes a data-attribute.
   Null is encoded as the literal "null" sentinel (not an empty attribute) so
   clear-selection actions keep their meaning through dataset dispatch. */
const button = (a, label, primary, off, who) => {
  const text = label || words(a.type);
  return `<button type="button" data-action="${esc(a.type)}"${
    Object.entries(a).filter(([k, v]) => k !== 'type' && v !== undefined).map(([k, v]) =>
      ` data-${kebab(k)}="${esc(v === null ? 'null' : v)}"`).join('')}${primary ? ' class="bc-primary"' : ''}${
    off ? ' disabled' : ''}${who ? ` aria-label="${esc(`${text} ${who}`)}"` : ''}>${esc(text)}</button>`;
};
const sameAction = (a, b) => {
  if (a === b) return true;
  if (!a || !b || a.type !== b.type) return false;
  const keys = (x) => Object.keys(x).filter((k) => x[k] !== undefined).sort();
  const ak = keys(a);
  const bk = keys(b);
  return ak.length === bk.length && ak.every((k, i) =>
    k === bk[i] && JSON.stringify(a[k]) === JSON.stringify(b[k]));
};
const shouldSkip = (a, skip) => {
  if (!skip) return false;
  if (typeof skip === 'function') return skip(a);
  if (skip instanceof Set) return skip.has(a);
  return skip.includes(a.type);
};
const takeAction = (list, used, type, match) => {
  const ok = (a) => a && a.type === type && (!match || match(a));
  const found = (list || []).find((a) => ok(a) && !used.has(a))
    || (list || []).find(ok);
  if (found) used.add(found);
  return found || null;
};
const takeSame = (list, used, target) => {
  if (!target) return null;
  const found = (list || []).find((a) => !used.has(a) && sameAction(a, target));
  const action = found || target;
  used.add(action);
  return action;
};
const collectPlayers = (vm) => {
  const players = [];
  const add = (p) => { if (p && p.playerId != null) players.push(p); };
  if (vm.identity) add({ ...vm.identity, playerId: vm.identity.playerId });
  (vm.squadInfo?.roster || []).forEach(add);
  (vm.battingStats || []).forEach(add);
  (vm.bowlingStats || []).forEach(add);
  (vm.pool || []).forEach(add);
  (vm.managedRoster || []).forEach(add);
  (vm.arrivals || []).forEach(add);
  (vm.finalRoster?.players || []).forEach(add);
  (vm.movements ? Object.values(vm.movements).flat() : []).forEach(add);
  (vm.clubLegends || []).forEach(add);
  (vm.leagueRecords || []).forEach(add);
  if (vm.leadingRunScorer) add(vm.leadingRunScorer);
  if (vm.leadingWicketTaker) add(vm.leadingWicketTaker);
  (vm.innings || []).forEach((i) => {
    (i.batting || []).forEach(add);
    (i.bowling || []).forEach(add);
  });
  if (vm.superOverRounds) {
    vm.superOverRounds.forEach((r) => {
      if (r.firstInnings?.bowlerId != null) {
        add({ playerId: r.firstInnings.bowlerId, name: r.firstInnings.bowlerName });
      }
      if (r.secondInnings?.bowlerId != null) {
        add({ playerId: r.secondInnings.bowlerId, name: r.secondInnings.bowlerName });
      }
    });
  }
  if (vm.potm) add({ ...vm.potm, name: vm.potm.playerName || vm.potm.name });
  (vm.secondaryAwards || []).forEach((a) => add({ ...a, name: a.playerName || a.name }));
  return players;
};
const playerNameFor = (vm, id) => {
  if (id == null) return '';
  const found = collectPlayers(vm).find((p) => Number(p.playerId) === Number(id));
  return found?.name || '';
};
const matchLabelFor = (vm, id) => {
  if (id == null) return '';
  const fx = (vm.fixtures || []).find((f) => f.matchId === id);
  if (fx) return `${clubText(fx.homeClub)} v ${clubText(fx.awayClub)}`;
  const match = (vm.bracket || []).find((m) => m.matchId === id);
  if (match) {
    return `${clubText(vm.clubsMap?.[match.homeClubId] || match.homeClubId)} v ${
      clubText(vm.clubsMap?.[match.awayClubId] || match.awayClubId)}`;
  }
  if (vm.lastResult?.matchId === id && vm.lastResult.matchTitle) return vm.lastResult.matchTitle;
  return '';
};
const actionLabel = (vm, a, repeated) => {
  if (a.type === 'OPEN_PLAYER_DOSSIER') {
    const name = playerNameFor(vm, a.playerId);
    return `Open dossier ${name || `player ${a.playerId ?? '—'}`}`;
  }
  if (a.type === 'OPEN_SCORECARD' || a.type === 'OPEN_FULL_SCORECARD') {
    const label = matchLabelFor(vm, a.matchId) || a.matchId || '';
    const prefix = a.type === 'OPEN_FULL_SCORECARD' ? 'Full scorecard' : 'Scorecard';
    return `${prefix}${label ? ` ${label}` : ''}`;
  }
  if (a.type === 'SELECT_TAB') return `Select tab: ${words(String(a.tab ?? '—'))}`;
  if (a.type === 'SELECT_INNINGS') return `Select innings ${a.inningsNumber ?? '—'}`;
  if (a.type === 'SET_STATS_SCOPE') return `Stats scope: ${words(String(a.scope ?? '—'))}`;
  return repeated ? `${words(a.type)}: ${Object.entries(a).filter(([k]) => k !== 'type')
    .map(([k, v]) => `${kebab(k).replace(/-/g, ' ')} ${v ?? 'none'}`).join(', ')}` : null;
};
const actions = (vm, skip = []) => {
  const list = (vm.actions || []).filter((a) => !shouldSkip(a, skip));
  return list.map((a) => button(a, actionLabel(vm, a,
    list.filter((b) => b.type === a.type).length > 1))).join('');
};
const controls = (vm, skip, lead = '') => {
  const a = lead + actions(vm, skip);
  return a ? `<div class="bc-controls" role="group" aria-label="Actions">${a}</div>` : '';
};
const rowActionsCell = (buttons) => buttons.filter(Boolean).length
  ? `<span class="bc-row-actions">${buttons.filter(Boolean).join(' ')}</span>`
  : val(null);
const table = (title, cols, rows, wide) => `<div class="bc-card${wide ? ' bc-wide' : ''}">
  <h3>${esc(title)}</h3>${rows.length ? `<div class="bc-scroll" tabindex="0" role="region" aria-label="${esc(title)} table"><table aria-label="${esc(title)}"><thead><tr>${
    cols.map((c) => `<th scope="col">${esc(c)}</th>`).join('')}</tr></thead><tbody>${
    rows.join('')}</tbody></table></div>` : '<p class="bc-note">Nothing to show yet.</p>'}</div>`;
const row = (cells, user) =>
  `<tr${user ? ' class="bc-user"' : ''}>${cells.map((c) => `<td>${c}</td>`).join('')}</tr>`;
const alert = (t) => (t ? `<div class="bc-alert" role="alert">${esc(t)}</div>` : '');

/* Batch A */
const good = (t) => (t ? `<div class="bc-good">${esc(t)}</div>` : '');
const note = (t) => (t ? `<p class="bc-note">${esc(t)}</p>` : '');
const grid = (inner) => `<div class="bc-grid">${inner}</div>`;
const rowButton = (list, used, type, match, label, who) => {
  const a = takeAction(list, used, type, match);
  return a ? button(a, label, false, false, who) : '';
};
function renderHub(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const n = vm.nextMatch;
  const tab = vm.activeTab || 'overview';
  const subtitle = [];
  if (vm.year != null) subtitle.push(String(vm.year));
  if (vm.currentRound != null) {
    subtitle.push(vm.totalRounds != null
      ? `Round ${vm.currentRound} of ${vm.totalRounds}` : `Round ${vm.currentRound}`);
  }
  let nextText = '';
  if (n) {
    const parts = [];
    if (n.round != null) parts.push(`round ${n.round}`);
    const opponent = n.opponent ? clubText(n.opponent) : '';
    if (opponent && opponent !== '—') parts.push(`v ${opponent}`);
    if (n.homeAway) parts.push(`(${n.homeAway})`);
    if (n.ground) parts.push(`at ${n.ground}`);
    if (parts.length) {
      nextText = `Next ${parts.join(' ')}`;
      if (n.xiBlockingReason) nextText += ` — ${n.xiBlockingReason}`;
    } else if (n.xiBlockingReason) {
      nextText = `Next — ${n.xiBlockingReason}`;
    }
  }
  const dossierBtn = (p, name) => p && p.playerId != null
    ? rowButton(list, used, 'OPEN_PLAYER_DOSSIER', (a) => a.playerId === p.playerId,
      'View', `dossier ${name || p.name || p.playerId}`)
    : '';
  const scorecardBtn = (matchId, label) => matchId != null
    ? rowButton(list, used, 'OPEN_SCORECARD', (a) => a.matchId === matchId,
      'View', `${label} scorecard`)
    : '';
  const quick = vm.tradesRemaining != null
    ? note(`${vm.tradesRemaining} trade${Number(vm.tradesRemaining) === 1 ? '' : 's'} remaining`)
    : '';
  let body = '';
  if (tab === 'fixtures') {
    const fixtures = (vm.fixtures || []).map((f) => {
      const label = `${clubText(f.homeClub)} v ${clubText(f.awayClub)}`;
      return row([val(f.round), `${club(f.homeClub)} v ${club(f.awayClub)}`, val(f.ground),
        val(f.resultText || f.status), scorecardBtn(f.matchId, label) || val(null)]);
    });
    body = grid(table('Fixtures', ['Rd', 'Match', 'Ground', 'Result', ''], fixtures));
  } else if (tab === 'standings') {
    const ladder = (vm.standings || []).map((r) => row([val(r.position), club(r.club),
      val(r.played), val(r.won), val(r.lost), val(r.nrr), val(r.points),
      r.qualified ? 'Qualified' : '—'], r.club?.isUser));
    body = grid(table('Ladder', ['#', 'Club', 'P', 'W', 'L', 'NRR', 'Pts', ''], ladder, true));
  } else if (tab === 'statistics') {
    const batting = (vm.battingStats || []).map((p) => row([val(p.name),
      val(p.clubShortName), val(p.runs), val(p.average), val(p.strikeRate),
      val(p.fifties), val(p.hundreds), dossierBtn(p, p.name) || val(null)]));
    const bowling = (vm.bowlingStats || []).map((p) => row([val(p.name),
      val(p.clubShortName), val(p.wickets), val(p.average), val(p.economy),
      dossierBtn(p, p.name) || val(null)]));
    body = grid(table('Batting', ['Player', 'Club', 'Runs', 'Avg', 'SR', '50s', '100s', ''], batting)
      + table('Bowling', ['Player', 'Club', 'Wkts', 'Avg', 'Econ', ''], bowling));
  } else if (tab === 'squad-info') {
    const sq = vm.squadInfo || {};
    const meta = [sq.groundName, sq.pitchProfile].filter((v) => v != null && v !== '').join(' · ');
    const stories = (sq.stories || []).map((s) => note(s)).join('');
    const roster = (sq.roster || []).map((p) => row([val(p.name), val(p.role), val(p.ovr),
      p.inXI ? 'XI' : '—', p.injured ? esc(p.injuryLabel || 'OUT') : 'Fit', val(p.form),
      dossierBtn(p, p.name) || val(null)]));
    body = `${note(meta)}${stories}${grid(table('Squad', ['Player', 'Role', 'OVR', 'XI', 'Status', 'Form', ''], roster, true))}`;
  } else {
    const brief = (vm.hubBrief?.managerBrief || []).map((b) => row([val(b.label), val(b.text)]));
    const last = vm.lastResult
      ? table('Last result', ['Rd', 'Match', 'Result', ''], [row([val(vm.lastResult.round),
        val(vm.lastResult.matchTitle), val(vm.lastResult.headline),
        vm.lastResult.scoreAvailable && vm.lastResult.matchId != null
          ? scorecardBtn(vm.lastResult.matchId, vm.lastResult.matchTitle || 'match') : val(null)])], true)
      : table('Last result', ['Rd', 'Match', 'Result', ''], [], true);
    const post = vm.postSeason ? note([vm.postSeason.isSeasonComplete ? 'Season complete' : null,
      vm.postSeason.primaryLabel, vm.postSeason.xiBlockingReason].filter(Boolean).join(' · ')) : '';
    body = `${post}${grid(table('Manager brief', ['Area', 'Detail'], brief, true) + last)}`;
  }
  return shell('Season hub', `${head('Season Hub', subtitle.join(' · '))}
    ${nextText ? good(nextText) : ''}${quick}
    ${body}${controls(vm, used)}`);
}
function renderDraft(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const pool = (vm.pool || []).map((p) => {
    const buttons = [];
    if (p.playerId != null) {
      const dossier = takeAction(list, used, 'OPEN_PLAYER_DOSSIER', (a) => a.playerId === p.playerId);
      if (dossier) buttons.push(button(dossier, 'View', false, false, `dossier ${p.name || p.playerId}`));
      let draft = takeAction(list, used, 'DRAFT_PLAYER', (a) => a.playerId === p.playerId);
      if (!draft && vm.canUserPick && !list.some((a) => a.type === 'DRAFT_PLAYER')) {
        draft = { type: 'DRAFT_PLAYER', playerId: p.playerId };
      }
      if (draft) buttons.push(button(draft, 'Draft', false, false, p.name || p.playerId));
    }
    return row([val(p.name), val(p.role), val(p.ovr), val(p.age),
      val(p.battingStyle), val(p.bowlingStyle), rowActionsCell(buttons)]);
  });
  const boardRows = (vm.board || []).map((b) => row([val(b.overall), club(b.club),
    val(b.player?.name), val(b.status)], b.club?.isUser));
  const boardBlock = vm.boardOpen
    ? table('Board', ['Pick', 'Club', 'Player', 'Status'], boardRows, true)
    : note('Draft board hidden.');
  const subtitle = [];
  if (vm.onTheClock) {
    const clock = vm.onTheClock.shortName || vm.onTheClock.name || vm.onTheClock.id;
    const pick = vm.currentOverallPick != null
      ? `Pick ${vm.currentOverallPick}${vm.totalPicks != null ? ` of ${vm.totalPicks}` : ''}`
      : null;
    subtitle.push([pick, `On the clock: ${clock ?? '—'}`].filter(Boolean).join(' · '));
  }
  return shell('Draft room', `${head('Draft Room', subtitle.join(' · '))}
    ${grid(table('Draft pool', ['Player', 'Role', 'OVR', 'Age', 'Bat', 'Bowl', ''], pool, true)
      + boardBlock)}${controls(vm, used)}`);
}
function renderSigning(vm = {}) {
  const wire = (vm.filteredWire || []).map((w) => row([val(w.day), val(w.playerName),
    val(w.clubShortName), val(w.status), val(w.headline)]));
  const subtitle = [];
  if (vm.day != null) {
    subtitle.push(`Day ${vm.day}${vm.totalDays != null ? ` of ${vm.totalDays}` : ''}`);
  }
  if (vm.joinedCount != null) subtitle.push(`${vm.joinedCount} joined`);
  if (vm.declinedCount != null) subtitle.push(`${vm.declinedCount} declined`);
  return shell('Signing window', `${head('Signing Window', subtitle.join(' · '))}
    ${grid(table('Wire', ['Day', 'Player', 'Club', 'Status', 'Headline'], wire, true))}${controls(vm)}`);
}
function renderTrades(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const t = vm.trade;
  if (!t) return shell('Trades', `${head('Trades')}${controls(vm, used)}`);
  const tradeSubtitle = t.tradesRemaining != null
    ? (t.tradesLimit != null ? `${t.tradesRemaining} of ${t.tradesLimit} trades left`
      : `${t.tradesRemaining} trade${Number(t.tradesRemaining) === 1 ? '' : 's'} left`)
    : '';
  const partnerRows = (t.partnerOptions || []).map((o) => {
    const selected = t.partnerSide?.clubId === o.clubId;
    const name = o.clubName || o.shortName || o.clubId;
    const action = takeAction(list, used, 'SELECT_TRADE_PARTNER', (a) => a.clubId === o.clubId);
    return row([val(name), val(o.shortName),
      selected ? 'Selected' : action ? button(action, 'Select', false, false, name) : val(null)]);
  });
  const sideCards = (x, sideKey, fallback) => {
    const s = x || {};
    const name = s.clubName || s.shortName || fallback;
    const player = (id) => (s.availablePlayers || []).find((p) => p.id === id);
    const pick = (id) => (s.availablePicks || []).find((p) => p.pickId === id);
    const clearPlayer = (slot) => list.find((a) => a.type === 'SET_TRADE_PLAYER' &&
      a.side === sideKey && a.slot === slot && a.playerId === null);
    const clearPick = (round) => list.find((a) => a.type === 'SET_TRADE_PICK' &&
      a.side === sideKey && a.round === round && a.pickId === null);
    const slotAllowed = (slot) => Boolean(clearPlayer(slot));
    const pickAllowed = (round) => Boolean(clearPick(round));
    const selectedRow = (label, value, clearAction, shownValue) => {
      if (clearAction) used.add(clearAction);
      return row([label, value, shownValue != null && clearAction
        ? button(clearAction, 'Clear', false, false, `${label} ${shownValue}`) : val(null)]);
    };
    const selected = table(`${name} selected`, ['Slot', 'Asset', ''], [
      selectedRow('Player 1', s.playerSlot1Id == null ? val(null)
        : val(player(s.playerSlot1Id)?.label || s.playerSlot1Id),
      clearPlayer(1), s.playerSlot1Id == null ? null : player(s.playerSlot1Id)?.label || s.playerSlot1Id),
      selectedRow('Player 2', s.playerSlot2Id == null ? val(null)
        : val(player(s.playerSlot2Id)?.label || s.playerSlot2Id),
      clearPlayer(2), s.playerSlot2Id == null ? null : player(s.playerSlot2Id)?.label || s.playerSlot2Id),
      selectedRow('Pick 1', s.pickRound1Id == null ? val(null)
        : val(pick(s.pickRound1Id)?.label || s.pickRound1Id),
      clearPick(1), s.pickRound1Id == null ? null : pick(s.pickRound1Id)?.label || s.pickRound1Id),
      selectedRow('Pick 2', s.pickRound2Id == null ? val(null)
        : val(pick(s.pickRound2Id)?.label || s.pickRound2Id),
      clearPick(2), s.pickRound2Id == null ? null : pick(s.pickRound2Id)?.label || s.pickRound2Id),
    ]);
    const players = (s.availablePlayers || []).length
      ? table(`${name} available players`, ['Player', 'OVR', 'Assign'],
        (s.availablePlayers || []).map((p) => row([val(p.label), val(p.ovr),
          [1, 2].filter(slotAllowed).map((slot) => button({
            type: 'SET_TRADE_PLAYER', side: sideKey, slot, playerId: p.id,
          }, `Slot ${slot}`, false, false, p.label || p.id)).join(' ') || val(null)])))
      : '';
    const picks = (s.availablePicks || []).length
      ? table(`${name} available picks`, ['Pick', 'Assign'],
        (s.availablePicks || []).map((pk) => row([val(pk.label),
          [pk.round].filter((round) => (round === 1 || round === 2) && pickAllowed(round))
            .map((round) => button({
              type: 'SET_TRADE_PICK', side: sideKey, round, pickId: pk.pickId,
            }, `Round ${round}`, false, false, pk.label || pk.pickId)).join(' ') || val(null)])))
      : '';
    return selected + players + picks;
  };
  const e = t.evaluation;
  const cards = (partnerRows.length ? table('Partner club', ['Partner', 'Short', ''], partnerRows, true) : '')
    + sideCards(t.userSide, 'user', 'Your club')
    + sideCards(t.partnerSide, 'partner', 'Partner club');
  return shell('Trades', `${head('Trades', tradeSubtitle)}
    ${e ? (e.severity === 'ok' ? good(e.message) : alert(e.message)) : ''}
    ${grid(cards)}${note(t.rulesNote)}${controls(vm, used)}`);
}

/* Batch B */
function renderScorecard(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const dossierBtn = (id, name) => id != null
    ? rowButton(list, used, 'OPEN_PLAYER_DOSSIER', (a) => a.playerId === id,
      'View', `dossier ${name || id}`)
    : '';
  const potm = vm.potm;
  const potmName = potm ? (potm.name || potm.playerName || '') : '';
  const potmTable = potmName
    ? table('Player of the match', ['Player', 'Reason', ''], [row([val(potmName), val(potm.reason),
      dossierBtn(potm.playerId, potmName) || val(null)])], true)
    : '';
  const allInnings = vm.innings || [];
  const selected = vm.activeInningsNumber == null ? null
    : allInnings.find((i) => i.inningsNumber === vm.activeInningsNumber);
  const innings = (selected ? [selected] : allInnings).map((i) => {
    const team = i.teamName || i.shortName || '—';
    const batting = (i.batting || []).map((b) => row([val(b.name), val(b.dismissal),
      val(b.runs), val(b.balls), val(b.fours), val(b.sixes),
      dossierBtn(b.playerId, b.name) || val(null)]));
    const bowling = (i.bowling || []).map((b) => row([val(b.name), val(b.overs),
      val(b.maidens), val(b.runs), val(b.wickets), val(b.economy),
      dossierBtn(b.playerId, b.name) || val(null)]));
    return table(`${team} batting — ${i.totalRuns ?? '—'}/${i.wickets ?? '—'}${
      i.oversText != null ? ` (${i.oversText})` : ''}`,
      ['Batter', 'Dismissal', 'R', 'B', '4s', '6s', ''], batting, true)
      + table('Bowling', ['Bowler', 'O', 'M', 'R', 'W', 'Econ', ''], bowling, true)
      + note(i.extrasText && `Extras: ${i.extrasText}`);
  }).join('');
  const soRows = (vm.superOverRounds || []).map((r) => {
    const first = r.firstInnings || {};
    const second = r.secondInnings || {};
    const firstText = `${first.shortName || first.teamName || '—'} ${first.totalText ?? '—'}`;
    const secondText = `${second.shortName || second.teamName || '—'} ${second.totalText ?? '—'}`;
    const buttons = [
      first.bowlerId != null ? dossierBtn(first.bowlerId, first.bowlerName || first.bowlerId) : '',
      second.bowlerId != null ? dossierBtn(second.bowlerId, second.bowlerName || second.bowlerId) : '',
    ];
    return row([val(r.roundNumber), val(firstText), val(secondText), val(r.outcomeText),
      rowActionsCell(buttons)]);
  });
  const superOver = (vm.superOverRounds || []).length
    ? table('Super over', ['Round', 'First innings', 'Second innings', 'Outcome', ''], soRows, true)
    : '';
  return shell('Scorecard', `${head(vm.title || 'Scorecard', vm.subtitle)}
    ${good(vm.resultHeadline)}${note(vm.legacyNotice)}${potmTable}
    <details open><summary>Full scorecard</summary>${controls(vm, (a) => a.type !== 'SELECT_INNINGS')}
      ${grid(innings || '<p class="bc-note">Scorecard not available yet.</p>')}${superOver}</details>
    ${controls(vm, (a) => used.has(a) || a.type === 'SELECT_INNINGS')}`);
}
function renderResult(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const pa = vm.primaryAction;
  const primary = pa ? takeSame(list, used, pa) : null;
  const awards = [...(vm.potm ? [vm.potm] : []), ...(vm.secondaryAwards || [])];
  const awardRows = awards.map((aw) => {
    const name = aw.playerName || aw.name || '';
    return row([val(aw.title), val(name), val(aw.clubShortName), val(aw.summaryText),
      aw.playerId != null
        ? rowButton(list, used, 'OPEN_PLAYER_DOSSIER', (a) => a.playerId === aw.playerId,
          'View', `dossier ${name || aw.playerId}`) || val(null)
        : val(null)]);
  });
  const cards = [vm.homeInnings, vm.awayInnings].filter(Boolean).map((i) => row([
    club(i.club), `${val(i.runs)}/${val(i.wickets)}`, val(i.oversText), val(i.runRate)]));
  const potm = vm.potm;
  const potmName = potm ? (potm.playerName || potm.name || '') : '';
  const potmLine = potmName
    ? `Player of the match: ${potmName}${potm.summaryText ? ` — ${potm.summaryText}` : ''}` : '';
  const superOver = (vm.superOver || []).map((r) => {
    const first = [r.firstBattingClub ? clubText(r.firstBattingClub) : null, r.firstScoreText]
      .filter(Boolean).join(' ');
    const second = [r.secondBattingClub ? clubText(r.secondBattingClub) : null, r.secondScoreText]
      .filter(Boolean).join(' ');
    const scores = first || second
      ? `${first || '—'} v ${second || '—'}${r.outcomeText ? ` — ${r.outcomeText}` : ''}` : r.outcomeText;
    return note(`Super Over ${r.roundNumber ?? '—'}${scores ? `: ${scores}` : ''}`);
  }).join('');
  return shell('Match result', `${head(vm.resultHeadline || 'Match Result',
    [vm.stageLabel, vm.venue].filter(Boolean).join(' · '))}
    ${good(potmLine)}${note(vm.noResultReason)}
    ${grid(table('Innings', ['Club', 'Score', 'Overs', 'RR'], cards, true)
      + table('Awards', ['Award', 'Player', 'Club', 'Summary', ''], awardRows, true))}
    ${superOver}${controls(vm, used, primary ? button(primary, vm.continuationLabel, true) : '')}`);
}
function renderFinals(vm = {}) {
  if (vm.status !== 'ready') {
    const message = vm.status === 'error' ? (vm.errorMessage || 'Finals unavailable.')
      : vm.status === 'loading' ? 'Loading…' : 'No finals yet.';
    return shell('Finals', `${head('Finals')}${vm.status === 'error' ? alert(message) : note(message)}`);
  }
  const clubNameText = (id) => {
    if (id == null) return '—';
    const entry = vm.clubsMap?.[id];
    return entry ? clubText(entry) : clubText(String(id));
  };
  const clubName = (id) => esc(clubNameText(id));
  const bracket = (vm.bracket || []).map((m) => {
    const home = clubName(m.homeClubId);
    const away = clubName(m.awayClubId);
    const label = `${clubNameText(m.homeClubId)} v ${clubNameText(m.awayClubId)}`;
    const score = m.scorecardAvailable && m.matchId
      ? button({ type: 'OPEN_SCORECARD', matchId: m.matchId }, 'View', false, false,
        `${label} scorecard`)
      : val(null);
    return row([m.stage === 'final' ? 'Final' : 'Semi-final',
      `${home} ${val(m.homeScore)} v ${away} ${val(m.awayScore)}`, val(m.venue),
      m.winnerClubId ? `${clubName(m.winnerClubId)}${m.marginText ? ` ${esc(m.marginText)}` : ''}` : 'To play',
      score]);
  });
  const pa = vm.primaryAction;
  const champion = vm.championClubId
    ? (vm.clubsMap?.[vm.championClubId]?.name || vm.championClubId) : '';
  const primary = pa?.action ? button(pa.action, pa.label, true) : '';
  const edit = vm.canEditXI && pa?.action?.type !== 'EDIT_FINALS_XI'
    ? button({ type: 'EDIT_FINALS_XI' }, 'Edit Playing XI') : '';
  return shell('Finals', `${head('Finals', vm.year != null ? `${vm.year} finals` : '')}${alert(vm.xiProblem)}
    ${good(champion && `Champions: ${champion}`)}
    ${grid(table('Bracket', ['Stage', 'Match', 'Venue', 'Result', ''], bracket, true))}
    ${controls(vm, edit || pa?.action?.type === 'EDIT_FINALS_XI' ? ['EDIT_FINALS_XI'] : [], primary + edit)}`);
}
function renderOffseason(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const retired = (vm.movements?.retired || []).map((r) => row([val(r.name), val(r.role), val(r.age)]));
  const playerRows = (listPlayers) => (listPlayers || []).map((p) =>
    row([val(p.name), val(p.role), val(p.ovr)]));
  const actionLabels = {
    REQUEST_RELEASE: 'Release',
    CONFIRM_RELEASE: 'Confirm release',
    REQUEST_FINAL_CUT: 'Cut',
    CONFIRM_FINAL_CUT: 'Confirm cut',
  };
  const rosterRowButtons = (p) => {
    const buttons = [];
    if (p.playerId != null) {
      const dossier = takeAction(list, used, 'OPEN_PLAYER_DOSSIER', (a) => a.playerId === p.playerId);
      if (dossier) buttons.push(button(dossier, 'View', false, false, `dossier ${p.name || p.playerId}`));
      Object.entries(actionLabels).forEach(([type, label]) => {
        const a = takeAction(list, used, type, (x) => x.playerId === p.playerId);
        if (a) buttons.push(button(a, label, false, false, p.name || p.playerId));
      });
    }
    return buttons;
  };
  const roster = (vm.managedRoster || []).map((p) => {
    const buttons = rosterRowButtons(p);
    const actionsCell = buttons.length ? rowActionsCell(buttons) : '';
    const disabledReason = p.releaseDisabled ? val(p.releaseDisabledReason) : '';
    return row([val(p.name), val(p.role), val(p.ovr),
      [actionsCell, disabledReason].filter(Boolean).join(' ') || val(null)]);
  });
  const released = playerRows(vm.movements?.released);
  const tradedOut = playerRows(vm.movements?.tradedOut);
  const incoming = playerRows(vm.movements?.incoming);
  const arrivals = playerRows(vm.arrivals);
  const finalRoster = playerRows(vm.finalRoster?.players);
  const finalNote = vm.finalRoster ? [
    vm.finalRoster.locked ? 'Final roster locked' : 'Final roster open',
    vm.finalRoster.overfullBy ? `Overfull by ${vm.finalRoster.overfullBy}` : null,
  ].filter(Boolean).join(' · ') : '';
  const collections = [
    table('Retirements', ['Player', 'Role', 'Age'], retired),
    table('Squad', ['Player', 'Role', 'OVR', ''], roster),
    released.length ? table('Released', ['Player', 'Role', 'OVR'], released) : '',
    tradedOut.length ? table('Traded out', ['Player', 'Role', 'OVR'], tradedOut) : '',
    incoming.length ? table('Incoming', ['Player', 'Role', 'OVR'], incoming) : '',
    arrivals.length ? table('Arrivals', ['Player', 'Role', 'OVR'], arrivals) : '',
    vm.finalRoster ? table('Final roster', ['Player', 'Role', 'OVR'], finalRoster) : '',
  ].join('');
  const subtitle = [vm.year, vm.phase ? words(vm.phase) : null]
    .filter((v) => v != null && v !== '').join(' · ');
  return shell('Offseason', `${head('Offseason', subtitle)}
    ${alert(vm.saveStatus?.message)}
    ${note(finalNote)}
    ${grid(collections)}${controls(vm, used)}`);
}
function renderDossier(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const p = vm.identity || {};
  const subtitle = [p.role, p.clubShortName, p.age != null ? `Age ${p.age}` : null]
    .filter((v) => v != null && v !== '').join(' · ');
  const tab = vm.activeTab || 'skills';
  const skills = (vm.skills || []).map((r) => {
    const pct = Number.isFinite(r.value) ? Math.max(0, Math.min(100, r.value)) : null;
    return row([val(r.label), pct == null ? '—' :
      `<div class="bc-bar" role="img" aria-label="${esc(r.label)} ${pct} of 100"><i style="width:${pct}%"></i></div>`,
      val(pct)]);
  });
  const phaseRows = (arr) => (arr || []).map((r) => row([val(r.phase),
    val(r.primaryValue), val(r.secondaryValue), val(r.rating)]));
  const statRow = (fallback, s) => s ? row([val(s.label || fallback), val(s.matches),
    val(s.runs), val(s.battingAvg), val(s.strikeRate), val(s.wickets), val(s.economy),
    val(s.bowlingAvg)]) : null;
  const careerRows = [statRow('Latest Season', vm.latestSeason),
    statRow('Career', vm.careerTotals)].filter(Boolean);
  const mgmt = vm.management;
  const mgmtRows = mgmt ? [
    row(['Contract years', val(mgmt.contractYearsRemaining)]),
    row(['Salary', val(mgmt.salaryText)]),
    row(['Morale', val(mgmt.morale)]),
    row(['Fitness', mgmt.fitnessPct != null ? `${esc(mgmt.fitnessPct)}%` : val(null)]),
    row(['Workload', val(mgmt.workloadStatus)]),
    row(['Trade value', val(mgmt.tradeValueText)]),
    row(['Notes', val((mgmt.notes || []).join(' · '))]),
  ] : [];
  let content = '';
  if (tab === 'phases') {
    content = grid(table('Batting phases', ['Phase', 'Primary', 'Secondary', 'Rating'],
      phaseRows(vm.battingPhases), true)
      + table('Bowling phases', ['Phase', 'Primary', 'Secondary', 'Rating'],
        phaseRows(vm.bowlingPhases), true));
  } else if (tab === 'career') {
    content = grid(table('Career', ['Line', 'M', 'Runs', 'Bat avg', 'SR', 'Wkts', 'Econ', 'Bowl avg'],
      careerRows, true));
  } else if (tab === 'management') {
    content = grid(table('Management', ['Item', 'Value'], mgmtRows, true));
  } else {
    content = grid(table('Ratings', ['Skill', '', 'Value'], skills, true));
  }
  const step = vm.battingOrderStepper;
  const stepNote = step ? note(`Batting order: slot ${step.currentSlot ?? '—'} of ${
    step.totalSlots ?? '—'}`) : '';
  const pa = vm.primaryFooterAction;
  const primary = pa ? takeSame(list, used, pa) : null;
  return shell('Player dossier', `${head(p.name || 'Player Dossier', subtitle)}
    ${alert(p.injuryLabel)}${stepNote}${content}${
      controls(vm, used, primary ? button(primary, vm.primaryFooterLabel, true) : '')}`);
}
function renderLegacy(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const dossierBtn = (id, name) => id != null
    ? rowButton(list, used, 'OPEN_PLAYER_DOSSIER', (a) => a.playerId === id,
      'View', `dossier ${name || id}`)
    : val(null);
  const v = vm.verdict || {};
  const verdict = [v.headline, v.managerScore != null ? `${v.managerScore}/${v.maxScore ?? '—'}` : null]
    .filter(Boolean).join(' — ');
  const honours = (vm.clubHonours || []).map((h) => row([val(h.rank), val(h.shortName),
    val(h.titles), val(h.wins)], h.isUser));
  const leaders = [vm.leadingRunScorer, vm.leadingWicketTaker].filter(Boolean).map((l) => row([
    val(l.name), val(l.clubShortName), val(l.valueText), val(l.subtitle),
    dossierBtn(l.playerId, l.name)]));
  const legends = (vm.clubLegends || []).map((l) => row([val(l.name), val(l.role),
    val(l.seasons), val(l.matches), val(l.primaryStatText), val(l.secondaryStatText),
    dossierBtn(l.playerId, l.name)]));
  const records = (vm.leagueRecords || []).map((r) => row([val(r.label),
    val(r.holderName), val(r.clubShortName), val(r.valueText), val(r.seasonText),
    dossierBtn(r.playerId, r.holderName)]));
  return shell('Career legacy', `${head('Career Legacy', v.tierBand)}
    ${good(verdict)}${note(v.narrative)}
    ${grid(table('Club honours', ['#', 'Club', 'Titles', 'Wins'], honours)
      + table('Leaders', ['Player', 'Club', 'Value', '', ''], leaders)
      + (legends.length ? table('Club legends',
        ['Player', 'Role', 'Seasons', 'Matches', 'Primary', 'Secondary', ''], legends, true) : '')
      + (records.length ? table('League records',
        ['Record', 'Holder', 'Club', 'Value', 'Season', ''], records, true) : ''))}${controls(vm, used)}`);
}
function renderTitle(vm = {}) {
  const i = vm.saveInfo || {};
  return shell('Title', `${head(vm.title || 'Global Champions Cricket', vm.subtitle)}
    ${good(i.saved && [i.clubName, i.seasonLabel, i.resumeNote].filter(Boolean).join(' · '))}
    ${alert(vm.storageWarning)}<div class="bc-controls">${(vm.actions || []).map((a) => button(a, null,
      a.type === vm.primaryCta, a.type === 'CONTINUE_CAREER' && vm.continueDisabled)).join('')}</div>`);
}
function renderChooseClub(vm = {}) {
  const list = vm.actions || [];
  const used = new Set();
  const clubs = (vm.clubs || []).map((c) => {
    const select = takeAction(list, used, 'SELECT_CLUB', (a) => a.clubId === c.clubId);
    return row([val(c.clubName), val(c.shortName), val(c.ground), val(c.traitPill),
      select ? button(select, 'Choose', false, false,
        c.clubName || c.shortName || c.clubId) : val(null)], c.clubId === vm.selectedClubId);
  });
  return shell('Choose club', `${head('Choose Your Club')}
    ${grid(table('Clubs', ['Club', 'Short', 'Ground', 'Trait', ''], clubs, true))}${controls(vm, used)}`);
}

module.exports = {
  BROADCAST_SCREENS_CSS: CSS, renderHub, renderDraft, renderSigning, renderTrades,
  renderScorecard, renderResult, renderFinals, renderOffseason, renderDossier,
  renderLegacy, renderTitle, renderChooseClub,
};
