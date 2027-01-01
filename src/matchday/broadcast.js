/* Match-day broadcast slice (Phase 3 prep): pure renderer over the
   extracted view-model. No globals, no engine rules, no state:
   renderMatchdayBroadcast(vm, extras) -> HTML string.
   extras (optional, all presentation-only): {potm, ladderImpact,
   moment} supplied by host when known; absent fields render
   nothing rather than invented facts. Speed/surge/bowler controls
   emit data-action attributes matching dispatch action types. */
'use strict';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g,
  (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const CSS = `
.md-bcast{font:14px/1.45 system-ui,sans-serif;color:#f3efe5;background:#101a2e;
  border-radius:12px;padding:12px;max-width:100%;box-sizing:border-box}
.md-bcast *{box-sizing:border-box}
.md-scorebug{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:baseline;
  background:#0c151c;border-bottom:3px solid #3ec6e0;padding:10px 12px;border-radius:8px}
.md-team{font-size:18px;font-weight:700;letter-spacing:.02em}
.md-score{font-size:28px;font-weight:800;font-variant-numeric:tabular-nums}
.md-meta{font-size:12px;color:#c9d6e4}
.md-need{font-size:13px;font-weight:600;color:#ffd98a}
.md-moment{margin:10px 0;padding:10px 12px;border-radius:8px;font-weight:700;
  background:#3a1020;color:#ffe3e8;border-left:5px solid #c75649}
.md-moment.boundary{background:#0d2b1d;color:#d9ffe9;border-left-color:#3ec6e0}
.md-moment.milestone{background:#33270a;color:#ffe9b8;border-left-color:#e7a842}
@media (prefers-reduced-motion:reduce){.md-bcast *{animation:none!important;transition:none!important}}
.md-grid{display:grid;grid-template-columns:1fr;gap:10px;margin-top:10px}
@media(min-width:700px){.md-grid{grid-template-columns:1fr 1fr}}
.md-card{background:#16233c;border-radius:8px;padding:10px 12px;min-width:0}
.md-card h3{margin:0 0 6px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:#9fd8ea}
.md-card table{width:100%;border-collapse:collapse;font-size:13px}
.md-card th{background:#0c151c;color:#f3efe5;text-align:left;padding:4px 6px;font-size:11px}
.md-card td{padding:4px 6px;font-variant-numeric:tabular-nums}
.md-controls{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.md-controls button{min-width:44px;min-height:44px;padding:8px 14px;border-radius:8px;
  border:1px solid #3ec6e0;background:#16233c;color:#f3efe5;font-size:14px;cursor:pointer}
.md-controls button[aria-pressed="true"]{background:#3ec6e0;color:#0c151c;font-weight:700}
.md-controls button:focus-visible{outline:3px solid #e7a842;outline-offset:2px}
.md-over{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
.md-ball{min-width:28px;text-align:center;padding:4px 0;border-radius:14px;
  background:#24365a;font-size:12px;font-weight:700}
.md-ball.w{background:#9e331f;color:#fff}.md-ball.b{background:#0e6b7d;color:#fff}
.md-result{margin-top:10px;padding:12px;border-radius:8px;background:#0d2b1d;color:#eafff2}
.md-result strong{font-size:17px}`;

function momentOf(vm, extras) {
  if (extras?.moment) return extras.moment;
  const events = vm.commentary || [];
  const last = events[events.length - 1];
  // Latest-ball wicket outranks any milestone the pair may be sitting on.
  if (last?.isWicket) return { kind: 'wicket', text: `WICKET — ${last.batterName} out. ${last.text}`.trim() };
  // Milestone only on the ball that crossed it (a six can jump 49->55
  // or 99->105, so a fixed 50-53/100-103 window misses it); with no
  // commentary, fall back to that full jump window.
  const crossed = (s, mark) => {
    if (s.runs < mark) return false;
    if (!last) return s.runs < mark + 6;
    if (last.batterName !== s.name) return false;
    const scored = parseInt(last.outcomeLabel, 10) || 0;
    return s.runs - scored < mark;
  };
  const hundred = (vm.strikers || []).find((s) => crossed(s, 100));
  const fifty = (vm.strikers || []).find((s) => crossed(s, 50) && !crossed(s, 100));
  if (hundred) return { kind: 'milestone', text: `Hundred — ${hundred.name} ${hundred.runs}* (${hundred.balls})` };
  if (fifty) return { kind: 'milestone', text: `Fifty — ${fifty.name} ${fifty.runs}* (${fifty.balls})` };
  const ev = [...events].reverse().find((e) => e.isWicket || e.isBoundary);
  if (!ev) return null;
  if (ev.isWicket) return { kind: 'wicket', text: `WICKET — ${ev.batterName} out. ${ev.text}`.trim() };
  return { kind: 'boundary', text: `${ev.outcomeLabel === '6' ? 'SIX' : 'FOUR'} — ${ev.batterName}. ${ev.text}`.trim() };
}

function wormSvg(vm) {
  const pts = vm.wormSparkline?.points || [];
  if (pts.length < 2) return '<p class="md-meta">Run worm builds as overs complete.</p>';
  const max = Math.max(vm.wormSparkline.maxTotal || 1, vm.target || 0, 1);
  const maxOver = Math.max(vm.maxOvers || 0, ...pts.map((p) => p.over || 0), 1);
  const xy = pts.map((p) =>
    `${((p.over || 0) / maxOver) * 100},${36 - (p.total / max) * 34}`).join(' ');
  const target = vm.target
    ? `<line x1="0" x2="100" y1="${36 - (vm.target / max) * 34}" y2="${36 - (vm.target / max) * 34}" stroke="#e7a842" stroke-dasharray="3 2"/>` : '';
  return `<svg viewBox="0 0 100 38" width="100%" height="76" role="img" aria-label="Run worm, ${esc(vm.wormSparkline.lastTotal)} runs">${target}<polyline points="${xy}" fill="none" stroke="#3ec6e0" stroke-width="1.6"/></svg>`;
}

function renderMatchdayBroadcast(vm, extras = {}) {
  const bat = vm.battingClub || {}, bowl = vm.bowlingClub || {};
  const moment = momentOf(vm, extras);
  const pair = vm.strikers || [];
  // Current stand only, host-supplied: summing both batters' innings
  // totals would count runs scored with previous partners.
  const stand = extras.partnership;
  const hasAction = (type, pred) => !Array.isArray(vm.actions)
    || vm.actions.some((a) => a.type === type && (!pred || pred(a)));
  const speeds = [1, 2, 4, 8].map((s) =>
    `<button type="button" data-action="SET_SIM_SPEED" data-speed="${s}" aria-pressed="${vm.simSpeed === s}">${s}x</button>`).join('');
  const surge = vm.powerplay?.canActivateSurge && hasAction('ACTIVATE_POWER_SURGE')
    ? '<button type="button" data-action="ACTIVATE_POWER_SURGE">Power Surge</button>' : '';
  // Each control gated on its own action: PLAY_NEXT_BALL alone must
  // not expose SIM_OVER (and vice versa) when the host omits one.
  const canPlay = vm.stage !== 'completed' && !vm.isSimulating && !vm.pendingBowlerSelection;
  const play = canPlay ? [
    hasAction('PLAY_NEXT_BALL')
      ? '<button type="button" data-action="PLAY_NEXT_BALL">Next ball</button>' : '',
    hasAction('SIM_OVER')
      ? '<button type="button" data-action="SIM_OVER">Sim over</button>' : '',
  ].join('') : '';
  const bowlerBtns = vm.pendingBowlerSelection
    ? (vm.bowlerOptions || []).filter((b) => b.eligibleNextOver
      && hasAction('SELECT_BOWLER', (a) => a.playerId === b.playerId)).map((b) =>
      `<button type="button" data-action="SELECT_BOWLER" data-player-id="${b.playerId}">${esc(b.name)} ${esc(b.overs)}-${b.wickets}-${b.runs}</button>`).join('') : '';
  const result = vm.stage === 'completed' ? `<div class="md-result" role="status">
    <strong>${esc(vm.resultHeadline || 'Match completed')}</strong>
    ${extras.potm ? `<div>Player of the match: ${esc(extras.potm)}</div>` : ''}
    ${extras.ladderImpact ? `<div>${esc(extras.ladderImpact)}</div>` : ''}</div>` : '';
  return `<section class="md-bcast" aria-label="Live match broadcast">
  <div class="md-scorebug">
    <span class="md-team">${esc(bat.shortName || bat.abbr || bat.name)}</span>
    <span class="md-score">${vm.runs}/${vm.wickets}</span>
    <span class="md-meta">(${esc(vm.oversText)}/${vm.maxOvers} ov) CRR ${esc(vm.crr)} · ${esc(vm.powerplay?.label || '')}</span>
    <span class="md-meta">v ${esc(bowl.shortName || bowl.abbr || bowl.name)} · ${esc(vm.venue)} · ${esc(vm.weather)}</span>
    ${vm.target != null && vm.stage !== 'completed'
      ? `<span class="md-need">Need ${vm.runsNeeded} off ${vm.ballsRemaining} balls (RRR ${esc(vm.rrr ?? '—')})</span>` : ''}
  </div>
  ${moment ? `<div class="md-moment ${esc(moment.kind)}" aria-live="polite">${esc(moment.text)}</div>` : ''}
  <div class="md-grid">
    <div class="md-card"><h3>Batting</h3><table><thead><tr><th>Batter</th><th>R</th><th>B</th><th>4s</th><th>6s</th><th>SR</th></tr></thead>
      <tbody>${pair.map((s) => `<tr><td>${esc(s.name)}${s.onStrike ? ' *' : ''}</td><td>${s.runs}</td><td>${s.balls}</td><td>${s.fours}</td><td>${s.sixes}</td><td>${esc(s.strikeRate)}</td></tr>`).join('')}</tbody></table>
      ${stand ? `<p class="md-meta">Current partnership: ${esc(stand.runs)} runs off ${esc(stand.balls)} balls</p>` : ''}
      ${vm.currentBowler ? `<p class="md-meta">Bowling: ${esc(vm.currentBowler.name)} ${esc(vm.currentBowler.overs)}-${vm.currentBowler.maidens}-${vm.currentBowler.runs}-${vm.currentBowler.wickets} (econ ${esc(vm.currentBowler.economy)})</p>` : ''}
      <div class="md-over" aria-label="This over">${(vm.thisOver || []).map((p) =>
        `<span class="md-ball ${p.isWicket ? 'w' : p.isBoundary ? 'b' : ''}">${esc(p.label)}</span>`).join('')}</div>
    </div>
    <div class="md-card"><h3>Run worm</h3>${wormSvg(vm)}
      <p class="md-meta">${vm.firstInningsSummary ? esc(vm.firstInningsSummary) : `Stage: ${esc(vm.stage)}`}</p></div>
  </div>
  <div class="md-controls" role="group" aria-label="Match controls">${play}${surge}${bowlerBtns}${speeds}</div>
  ${result}</section>`;
}

module.exports = { renderMatchdayBroadcast, BROADCAST_CSS: CSS, momentOf };
