"""Match-day slice step 1 gate: src/matchday equivalence vs adapter.

The extracted view-model/dispatch must deep-equal
src/adapters/liveMatchday1038.js (the code inside frozen 10.55)
across synthetic match states, and dispatch must behave identically
(engine-preferred, GCC8 fallback, mutation fallback, illegal throws,
override short-circuit). No playable/visual change is involved.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NODE = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const root = process.argv[1];

const resolveClub = (state, c) => ({
  id: Number(c?.id ?? 0), abbr: c?.abbr ?? c?.shortName ?? '',
  name: c?.name ?? '', shortName: c?.shortName ?? c?.abbr ?? '',
  isUser: Boolean(c?.isUser),
});
const sandbox = { console, window: { GCCClubResolver: { resolveClub } } };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(root + '/src/adapters/liveMatchday1038.js', 'utf8'), sandbox);
const adapter = sandbox.window.GCCLiveMatchday;
const { createMatchday } = require(root + '/src/matchday/index.js');
const slice = createMatchday({ resolveClub, host: () => sandbox.window });

const base = (over) => Object.assign({
  year: 2012, userClubId: 1,
  liveMatch: {
    round: 3, venue: 'MCG', pitchTrait: 'True Bounce', weather: 'Clear',
    inningsNumber: 1,
    battingTeam: { id: 1, name: 'Melbourne Stars', shortName: 'MLS', isUser: true },
    bowlingTeam: { id: 2, name: 'Sydney Sixers', shortName: 'SYS', isUser: false },
    runs: 40, wickets: 1, balls: 30, maxOvers: 20, simSpeed: 2,
    strikers: [
      { playerId: 11, name: 'A. Finch', runs: 24, balls: 15, fours: 3, sixes: 1, onStrike: true },
      { playerId: 12, name: 'G. Maxwell', runs: 10, balls: 8, fours: 1, sixes: 0, onStrike: false },
    ],
    currentBowler: { playerId: 51, name: 'S. Abbott', balls: 12, maidens: 0, runs: 18, wickets: 1 },
    thisOver: [{ ballInOver: 1, label: '4', runs: 4, isBoundary: true }],
    runWorm: [{ over: 5, firstInningsRuns: 40, inPowerplay: false }],
    events: [{ id: 'e1', overBall: '4.6', bowlerName: 'S. Abbott', batterName: 'A. Finch', outcomeLabel: '4', text: 'Four', isBoundary: true }],
  },
}, over || {});

const states = {
  opening: base(),
  surgeAvailable: (() => { const s = base(); s.liveMatch.balls = 66; s.liveMatch.runs = 90; return s; })(),
  surgeActive: (() => { const s = base(); s.liveMatch.balls = 72; s.liveMatch.surgeActive = true; s.liveMatch.surgeStartOver = 11; s.liveMatch.surgeEndOver = 13; return s; })(),
  secondInnings: (() => { const s = base(); Object.assign(s.liveMatch, { inningsNumber: 2, firstInningsRuns: 174, runs: 82, balls: 54 }); return s; })(),
  pendingBowler: (() => { const s = base(); const m = s.liveMatch;
    m.battingTeam = { id: 2, name: 'Sydney Sixers', shortName: 'SYS', isUser: false };
    m.bowlingTeam = { id: 1, name: 'Melbourne Stars', shortName: 'MLS', isUser: true };
    m.balls = 36; m.currentBowler = null; m.lastBowlerId = 21;
    m.bowlerOptions = [
      { playerId: 21, name: 'A. Zampa', balls: 12, runs: 14, wickets: 1 },
      { playerId: 22, name: 'H. Rauf', balls: 24, runs: 30, wickets: 2 },
      { playerId: 23, name: 'M. Stoinis', balls: 12, runs: 16, wickets: 0 },
    ]; return s; })(),
  inningsBreak: (() => { const s = base(); s.liveMatch.inningsBreak = true; return s; })(),
  superOver: (() => { const s = base(); Object.assign(s.liveMatch, { isSuperOver: true, maxOvers: 1, balls: 3, runs: 8 }); return s; })(),
  completed: (() => { const s = base(); Object.assign(s.liveMatch, { completed: true, resultHeadline: 'Stars won by 6 wickets' }); return s; })(),
  simulating: (() => { const s = base(); s.liveMatch.isSimulating = true; return s; })(),
  rain: (() => { const s = base(); Object.assign(s.liveMatch, { rainInterrupted: true, revisedTarget: 150, revisedOvers: 17 }); return s; })(),
  empty: {},
};
for (const [name, state] of Object.entries(states)) {
  assert.deepStrictEqual(
    JSON.parse(JSON.stringify(slice.getViewModel(state))),
    JSON.parse(JSON.stringify(adapter.buildLiveMatchdayViewModel(state))),
    'view-model mismatch: ' + name);
}

// Default reads use the same live host state as dispatch, with no global window.
for (const host of [sandbox.window, () => sandbox.window]) {
  const matchday = createMatchday({ resolveClub, host });
  sandbox.window.GCC = { state: base() };
  assert.strictEqual(matchday.getViewModel().runs, 40);
  sandbox.window.GCC = { state: base() };
  sandbox.window.GCC.state.liveMatch.runs = 65;
  assert.strictEqual(matchday.getViewModel().runs, 65);
  const action = matchday.getViewModel().actions.find((a) => a.type === 'SET_SIM_SPEED' && a.speed === 4);
  assert.deepStrictEqual(matchday.dispatch(action), { ok: true });
  assert.strictEqual(matchday.getViewModel().simSpeed, 4);
}

// Dispatch parity: run same action on twin states via adapter & slice.
function twin(state, action, engine) {
  const a = JSON.parse(JSON.stringify(state));
  const b = JSON.parse(JSON.stringify(state));
  const callsA = [], callsB = [];
  const mk = (calls, st) => ({
    state: st,
    GCC: { state: st,
      playNextBall: () => calls.push('playNextBall'),
      activatePowerSurge: () => calls.push('activatePowerSurge'),
      selectNextBowler: (id) => calls.push('selectNextBowler:' + id) },
    GCC8: { dispatch: (n, args) => calls.push('dispatch:' + n + ':' + JSON.stringify(args ?? null)),
            render: () => calls.push('render') },
  });
  let ra, rb, ea = null, eb = null;
  try { ra = adapter.dispatchLiveMatchdayAction(action, engine ? mk(callsA, a) : undefined); } catch (e) { ea = e.message; }
  // Adapter without override reads sandbox window; give slice same host.
  sandbox.window.GCC = mk(callsA, a).GCC; sandbox.window.GCC8 = mk(callsA, a).GCC8;
  try { rb = slice.dispatch(action, engine ? mk(callsB, b) : undefined); } catch (e) { eb = e.message; }
  assert.strictEqual(ea, eb, 'throw mismatch ' + action.type);
  assert.strictEqual(JSON.stringify(rb), JSON.stringify(ra), 'result mismatch ' + action.type);
  if (engine) assert.deepStrictEqual(callsB, callsA, 'calls mismatch ' + action.type);
  assert.deepStrictEqual(b, a, 'state mismatch ' + action.type);
}
twin(states.opening, { type: 'PLAY_NEXT_BALL' }, true);
twin(states.surgeAvailable, { type: 'ACTIVATE_POWER_SURGE' }, true);
twin(states.pendingBowler, { type: 'SELECT_BOWLER', playerId: 23 }, true);
twin(states.opening, { type: 'SET_SIM_SPEED', speed: 4 }, true);
twin(states.opening, { type: 'OPEN_PLAYER_DOSSIER', playerId: 11 }, true);
twin(states.completed, { type: 'VIEW_MATCH_RESULT' }, true);
twin(states.opening, { type: 'ACTIVATE_POWER_SURGE' }, true); // illegal: throws both
twin(states.opening, { type: 'NOPE' }, true);
// Parity gap closure: fallback, override, separate hosts, no override.
function twinMode(state, action, mode) {
  const a = JSON.parse(JSON.stringify(state));
  const b = JSON.parse(JSON.stringify(state));
  const callsA = [], callsB = [];
  const mk = (calls, st) => {
    const host = { state: st, GCC: { state: st },
      GCC8: { dispatch: (n, args) => calls.push('dispatch:' + n + ':' + JSON.stringify(args ?? null)),
              render: () => calls.push('render') } };
    if (mode === 'override') host.applyLiveMatchdayAction = (act) => {
      calls.push('apply:' + act.type); st.liveMatch.simSpeed = 8; };
    return host;
  };
  let ra, rb, ea = null, eb = null;
  if (mode === 'separate') {
    const hostA = mk(callsA, a); hostA.GCC.playNextBall = () => callsA.push('playNextBall');
    sandbox.window.GCC = hostA.GCC; sandbox.window.GCC8 = hostA.GCC8;
    const hostB = mk(callsB, b); hostB.GCC.playNextBall = () => callsB.push('playNextBall');
    const sliceB = createMatchday({ resolveClub, host: hostB });
    try { ra = adapter.dispatchLiveMatchdayAction(action); } catch (e) { ea = e.message; }
    try { rb = sliceB.dispatch(action); } catch (e) { eb = e.message; }
  } else {
    try { ra = adapter.dispatchLiveMatchdayAction(action, mk(callsA, a)); } catch (e) { ea = e.message; }
    try { rb = slice.dispatch(action, mk(callsB, b)); } catch (e) { eb = e.message; }
  }
  assert.strictEqual(ea, eb, mode + ' throw mismatch ' + action.type);
  assert.strictEqual(JSON.stringify(rb), JSON.stringify(ra), mode + ' result mismatch ' + action.type);
  assert.deepStrictEqual(callsB, callsA, mode + ' calls mismatch ' + action.type);
  assert.deepStrictEqual(b, a, mode + ' state mismatch ' + action.type);
  return { a, callsA };
}
// GCC8 fallback: no playNextBall on GCC.
let r = twinMode(states.opening, { type: 'PLAY_NEXT_BALL' }, 'fallback');
assert.ok(r.callsA.includes('dispatch:playBall:null'), 'GCC8 fallback not executed');
// Mutation fallback: surge + bowler with engine methods removed.
r = twinMode(states.surgeAvailable, { type: 'ACTIVATE_POWER_SURGE' }, 'fallback');
assert.strictEqual(r.a.liveMatch.surgeActive, true);
assert.strictEqual(r.a.liveMatch.surgeEndOver, r.a.liveMatch.surgeStartOver + 2);
r = twinMode(states.pendingBowler, { type: 'SELECT_BOWLER', playerId: 23 }, 'fallback');
assert.strictEqual(r.a.liveMatch.pendingBowlerSelection, false);
assert.strictEqual(r.a.liveMatch.currentBowler.playerId, 23);
// Override callback short-circuit parity.
r = twinMode(states.opening, { type: 'SET_SIM_SPEED', speed: 4 }, 'override');
assert.deepStrictEqual(r.callsA, ['apply:SET_SIM_SPEED']);
assert.strictEqual(r.a.liveMatch.simSpeed, 8);
// Valid dispatch without override, separate hosts (no shared masking).
r = twinMode(states.opening, { type: 'PLAY_NEXT_BALL' }, 'separate');
assert.deepStrictEqual(r.callsA, ['playNextBall', 'render']);
// Zero direct window.* globals in extracted modules.
for (const f of ['viewModel.js', 'dispatch.js', 'index.js']) {
  const src = fs.readFileSync(root + '/src/matchday/' + f, 'utf8');
  assert.ok(!/window\./.test(src), 'window.* leak in src/matchday/' + f);
}
assert.strictEqual(JSON.stringify(slice.dispatch(null)), JSON.stringify({ ok: false, error: 'Invalid Live Matchday action.' }));
// GameHost normalisation: illegal becomes rejection, never throws.
const rej = slice.hostDispatch({ type: 'ACTIVATE_POWER_SURGE' }, { state: states.opening, GCC: {}, GCC8: {} });
assert.strictEqual(rej.ok, false); assert.match(rej.error, /Illegal Live Matchday action/);
assert.strictEqual(slice.route, 'match');
console.log('matchday_slice OK states=' + Object.keys(states).length);
"""


def main():
    out = subprocess.run(
        ["node", "-e", NODE, str(ROOT)],
        capture_output=True, text=True, timeout=60)
    print(out.stdout.strip())
    if out.returncode != 0:
        raise SystemExit(out.stderr)


if __name__ == "__main__":
    main()
