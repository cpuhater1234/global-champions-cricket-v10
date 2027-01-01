"""Match-day slice step 1 gate: src/matchday equivalence vs adapter.

The extracted view-model/dispatch must deep-equal
src/adapters/liveMatchday1038.js (the code inside frozen 10.55)
across synthetic match states, and dispatch must behave identically
(engine-preferred, GCC8 fallback, mutation fallback, override callback
short-circuit, illegal throws) with independent adapter/slice hosts.
No playable/visual change is involved.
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
const adapterSource = fs.readFileSync(root + '/src/adapters/liveMatchday1038.js', 'utf8');
function loadAdapter(host) {
  const sandbox = {
    console,
    window: Object.assign({ GCCClubResolver: { resolveClub } }, host),
  };
  vm.createContext(sandbox);
  vm.runInContext(adapterSource, sandbox);
  return sandbox.window.GCCLiveMatchday;
}
const { createMatchday } = require(root + '/src/matchday/index.js');
const { createMatchdayViewModel: makeViewModel } = require(root + '/src/matchday/viewModel.js');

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
const slice = createMatchday({ resolveClub, host: () => ({}) });
const adapter = loadAdapter({});
for (const [name, state] of Object.entries(states)) {
  assert.deepStrictEqual(
    JSON.parse(JSON.stringify(slice.getViewModel(state))),
    JSON.parse(JSON.stringify(adapter.buildLiveMatchdayViewModel(state))),
    'view-model mismatch: ' + name);
}

// Host-only injection: getViewModel() with no state must read the same live
// host.GCC.state as dispatch, for both host bundles and host functions, with
// separate hosts and states for adapter and slice.
for (const useFn of [false, true]) {
  const label = useFn ? 'host function' : 'host bundle';
  const sliceHost = { GCC: { state: JSON.parse(JSON.stringify(states.opening)) } };
  const adapterState = JSON.parse(JSON.stringify(states.opening));
  const defaultAdapter = loadAdapter({ GCC: { state: adapterState } });
  const defaultSlice = createMatchday({
    resolveClub,
    host: useFn ? () => sliceHost : sliceHost,
  });
  const assertDefaultParity = (what) => assert.deepStrictEqual(
    JSON.parse(JSON.stringify(defaultSlice.getViewModel())),
    JSON.parse(JSON.stringify(defaultAdapter.buildLiveMatchdayViewModel())),
    'view-model mismatch: ' + what + ' (' + label + ')');
  assertDefaultParity('host default state');
  assert.strictEqual(defaultSlice.getViewModel().matchId, '2012/r3/MLS/SYS');
  assert.strictEqual(defaultSlice.getViewModel().runs, 40);
  sliceHost.GCC.state.liveMatch.runs = 65;
  adapterState.liveMatch.runs = 65;
  assertDefaultParity('host live state');
  assert.strictEqual(defaultSlice.getViewModel().runs, 65);
  const speedAction = defaultSlice.getViewModel().actions.find(
    (a) => a.type === 'SET_SIM_SPEED' && a.speed === 4);
  assert.ok(speedAction, 'SET_SIM_SPEED action missing for ' + label);
  assert.deepStrictEqual(
    JSON.parse(JSON.stringify(defaultSlice.dispatch(speedAction))), { ok: true });
  assert.strictEqual(defaultSlice.getViewModel().simSpeed, 4);
  defaultAdapter.dispatchLiveMatchdayAction(speedAction);
  assertDefaultParity('state after dispatch');
}
const directVm = makeViewModel({
  resolveClub,
  host: { GCC: { state: JSON.parse(JSON.stringify(states.opening)) } },
});
assert.deepStrictEqual(
  JSON.parse(JSON.stringify(directVm.buildLiveMatchdayViewModel())),
  JSON.parse(JSON.stringify(loadAdapter({ GCC: {
    state: JSON.parse(JSON.stringify(states.opening)),
  } }).buildLiveMatchdayViewModel())),
  'view-model mismatch: direct host default state');

function makeHost(state, calls, opts = {}) {
  const host = { GCC: { state }, GCC8: {} };
  if (opts.engine) {
    Object.assign(host.GCC, {
      playNextBall: () => calls.push('GCC.playNextBall'),
      activatePowerSurge: () => calls.push('GCC.activatePowerSurge'),
      selectNextBowler: (id) => calls.push('GCC.selectNextBowler:' + id),
      simOver: () => calls.push('GCC.simOver'),
      simInnings: () => calls.push('GCC.simInnings'),
      simMatch: () => calls.push('GCC.simMatch'),
    });
  }
  if (opts.gcc8) {
    host.GCC8 = {
      dispatch: (name, args) => calls.push(
        'GCC8.dispatch:' + name + ':' + JSON.stringify(args ?? null)),
      render: (flag) => calls.push('GCC8.render:' + flag),
    };
  }
  if (opts.scorecards) {
    host.GCCScorecards = {
      dispatch: (action) => calls.push(
        'GCCScorecards.dispatch:' + JSON.stringify(action)),
    };
  }
  return host;
}

// Dispatch parity: each twin gets independent adapter/slice states, hosts,
// and call logs. Host mode calls without an override; override mode supplies
// applyLiveMatchdayAction and must short-circuit.
function twin(label, state, action, opts = {}) {
  const hostOpts = opts.host || {};
  const useOverride = opts.mode === 'override';
  const aState = JSON.parse(JSON.stringify(state));
  const bState = JSON.parse(JSON.stringify(state));
  const callsA = [], callsB = [];
  const hostA = makeHost(aState, callsA, hostOpts);
  const hostB = makeHost(bState, callsB, hostOpts);
  let overrideA, overrideB;
  if (useOverride) {
    overrideA = {
      state: aState, GCC: hostA.GCC, GCC8: hostA.GCC8,
      applyLiveMatchdayAction: (a) => {
        callsA.push('applyLiveMatchdayAction:' + JSON.stringify(a));
        if (opts.mutateOverride) aState.liveMatch.runs += 5;
      },
    };
    overrideB = {
      state: bState, GCC: hostB.GCC, GCC8: hostB.GCC8,
      applyLiveMatchdayAction: (a) => {
        callsB.push('applyLiveMatchdayAction:' + JSON.stringify(a));
        if (opts.mutateOverride) bState.liveMatch.runs += 5;
      },
    };
  }
  const ad = loadAdapter(hostA);
  const sl = createMatchday({ resolveClub, host: () => hostB });
  let ra, rb, ea = null, eb = null;
  try { ra = ad.dispatchLiveMatchdayAction(action, overrideA); } catch (e) { ea = e.message; }
  try { rb = sl.dispatch(action, overrideB); } catch (e) { eb = e.message; }
  assert.strictEqual(ea, eb, 'throw mismatch ' + label);
  if (opts.throws) {
    assert.ok(ea !== null, 'expected throw ' + label);
    assert.match(ea, opts.throws, 'throw message ' + label);
  } else {
    assert.strictEqual(ea, null, 'unexpected throw ' + label);
  }
  assert.strictEqual(JSON.stringify(rb), JSON.stringify(ra), 'result mismatch ' + label);
  assert.deepStrictEqual(callsB, callsA, 'calls mismatch ' + label);
  assert.deepStrictEqual(bState, aState, 'state mismatch ' + label);
  return {
    calls: callsA,
    result: ra === undefined ? undefined : JSON.parse(JSON.stringify(ra)),
    state: aState,
  };
}

const ENGINE = { engine: true, gcc8: true };
const GCC8 = { gcc8: true };
const MUTATION = {};
const SCORECARDS = { gcc8: true, scorecards: true };
const MATCH_ID = '2012/r3/MLS/SYS';

// Engine-preferred host dispatch (no override).
let r;
r = twin('engine PLAY_NEXT_BALL', states.opening, { type: 'PLAY_NEXT_BALL' }, { host: ENGINE });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['GCC.playNextBall', 'GCC8.render:true']);
r = twin('engine ACTIVATE_POWER_SURGE', states.surgeAvailable,
  { type: 'ACTIVATE_POWER_SURGE' }, { host: ENGINE });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['GCC.activatePowerSurge', 'GCC8.render:true']);
r = twin('engine SELECT_BOWLER', states.pendingBowler,
  { type: 'SELECT_BOWLER', playerId: 23 }, { host: ENGINE });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['GCC.selectNextBowler:23', 'GCC8.render:true']);
r = twin('engine SIM_OVER', states.opening, { type: 'SIM_OVER' }, { host: ENGINE });
assert.deepStrictEqual(r.calls, ['GCC.simOver', 'GCC8.render:true']);
r = twin('engine SIM_INNINGS', states.opening, { type: 'SIM_INNINGS' }, { host: ENGINE });
assert.deepStrictEqual(r.calls, ['GCC.simInnings', 'GCC8.render:true']);
r = twin('engine SIM_MATCH', states.opening, { type: 'SIM_MATCH' }, { host: ENGINE });
assert.deepStrictEqual(r.calls, ['GCC.simMatch', 'GCC8.render:true']);
r = twin('engine SET_SIM_SPEED', states.opening,
  { type: 'SET_SIM_SPEED', speed: 4 }, { host: ENGINE });
assert.deepStrictEqual(r.result, { ok: true });
assert.strictEqual(r.state.liveMatch.simSpeed, 4);
assert.deepStrictEqual(r.calls, ['GCC8.render:true']);

// Scorecard host preferred over GCC8 fallback.
r = twin('scorecards OPEN_FULL_SCORECARD', states.opening,
  { type: 'OPEN_FULL_SCORECARD' }, { host: SCORECARDS });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, [
  'GCCScorecards.dispatch:' + JSON.stringify({ type: 'OPEN_SCORECARD', matchId: MATCH_ID }),
  'GCC8.render:true',
]);

// GCC8-only host: play/sim fall back to GCC8 dispatch, while surge/bowler
// use the direct state-mutation fallback because the engine methods are gone.
r = twin('gcc8 PLAY_NEXT_BALL', states.opening,
  { type: 'PLAY_NEXT_BALL' }, { host: GCC8 });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['GCC8.dispatch:playBall:null', 'GCC8.render:true']);
r = twin('gcc8 SIM_OVER', states.opening, { type: 'SIM_OVER' }, { host: GCC8 });
assert.deepStrictEqual(r.calls, ['GCC8.dispatch:simOver:null', 'GCC8.render:true']);
r = twin('gcc8 SIM_INNINGS', states.opening, { type: 'SIM_INNINGS' }, { host: GCC8 });
assert.deepStrictEqual(r.calls, ['GCC8.dispatch:simInnings:null', 'GCC8.render:true']);
r = twin('gcc8 SIM_MATCH', states.opening, { type: 'SIM_MATCH' }, { host: GCC8 });
assert.deepStrictEqual(r.calls, ['GCC8.dispatch:simMatch:null', 'GCC8.render:true']);
r = twin('gcc8 OPEN_FULL_SCORECARD', states.opening,
  { type: 'OPEN_FULL_SCORECARD' }, { host: GCC8 });
assert.deepStrictEqual(r.calls, [
  'GCC8.dispatch:scorecard:' + JSON.stringify([MATCH_ID]),
  'GCC8.render:true',
]);
r = twin('gcc8 VIEW_MATCH_RESULT', states.completed,
  { type: 'VIEW_MATCH_RESULT' }, { host: GCC8 });
assert.deepStrictEqual(r.calls, [
  'GCC8.dispatch:matchResult:' + JSON.stringify([MATCH_ID]),
  'GCC8.render:true',
]);
r = twin('gcc8 OPEN_PLAYER_DOSSIER', states.opening,
  { type: 'OPEN_PLAYER_DOSSIER', playerId: 11 }, { host: GCC8 });
assert.deepStrictEqual(r.calls, [
  'GCC8.dispatch:player:' + JSON.stringify([11]),
  'GCC8.render:true',
]);
r = twin('gcc8 ACTIVATE_POWER_SURGE mutation', states.surgeAvailable,
  { type: 'ACTIVATE_POWER_SURGE' }, { host: GCC8 });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['GCC8.render:true']);
assert.strictEqual(r.state.liveMatch.surgeActive, true);
assert.strictEqual(r.state.liveMatch.surgeStartOver, 11);
assert.strictEqual(r.state.liveMatch.surgeEndOver, 13);
r = twin('gcc8 SELECT_BOWLER mutation', states.pendingBowler,
  { type: 'SELECT_BOWLER', playerId: 23 }, { host: GCC8 });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['GCC8.render:true']);
assert.strictEqual(r.state.liveMatch.pendingBowlerSelection, false);
assert.strictEqual(r.state.liveMatch.currentBowler.playerId, 23);
r = twin('gcc8 SET_SIM_SPEED', states.opening,
  { type: 'SET_SIM_SPEED', speed: 8 }, { host: GCC8 });
assert.deepStrictEqual(r.result, { ok: true });
assert.strictEqual(r.state.liveMatch.simSpeed, 8);
assert.deepStrictEqual(r.calls, ['GCC8.render:true']);

// Mutation-only host: no engine methods and no GCC8 dispatcher/renderer.
r = twin('mutation ACTIVATE_POWER_SURGE', states.surgeAvailable,
  { type: 'ACTIVATE_POWER_SURGE' }, { host: MUTATION });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, []);
assert.strictEqual(r.state.liveMatch.surgeActive, true);
assert.strictEqual(r.state.liveMatch.surgeStartOver, 11);
assert.strictEqual(r.state.liveMatch.surgeEndOver, 13);
r = twin('mutation SELECT_BOWLER', states.pendingBowler,
  { type: 'SELECT_BOWLER', playerId: 23 }, { host: MUTATION });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, []);
assert.strictEqual(r.state.liveMatch.pendingBowlerSelection, false);
assert.strictEqual(r.state.liveMatch.currentBowler.playerId, 23);
r = twin('mutation SET_SIM_SPEED', states.opening,
  { type: 'SET_SIM_SPEED', speed: 8 }, { host: MUTATION });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, []);
assert.strictEqual(r.state.liveMatch.simSpeed, 8);
r = twin('mutation PLAY_NEXT_BALL no host', states.opening,
  { type: 'PLAY_NEXT_BALL' }, { host: MUTATION });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, []);
assert.deepStrictEqual(r.state, states.opening);

// applyLiveMatchdayAction override short-circuits dispatch, state mutation,
// engine calls and render, even when engine/GCC8 methods are available.
r = twin('override PLAY_NEXT_BALL', states.opening,
  { type: 'PLAY_NEXT_BALL' }, { mode: 'override', host: ENGINE });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['applyLiveMatchdayAction:{"type":"PLAY_NEXT_BALL"}']);
assert.deepStrictEqual(r.state, states.opening);
r = twin('override SET_SIM_SPEED', states.surgeAvailable,
  { type: 'SET_SIM_SPEED', speed: 8 }, { mode: 'override', host: ENGINE });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['applyLiveMatchdayAction:{"type":"SET_SIM_SPEED","speed":8}']);
assert.deepStrictEqual(r.state, states.surgeAvailable);
r = twin('override callback mutation', states.opening,
  { type: 'SET_SIM_SPEED', speed: 8 },
  { mode: 'override', host: ENGINE, mutateOverride: true });
assert.deepStrictEqual(r.result, { ok: true });
assert.deepStrictEqual(r.calls, ['applyLiveMatchdayAction:{"type":"SET_SIM_SPEED","speed":8}']);
assert.strictEqual(r.state.liveMatch.runs, 45);
assert.strictEqual(r.state.liveMatch.simSpeed, 2);

// Extracted modules must not reference direct window.* globals.
for (const f of ['viewModel.js', 'dispatch.js', 'index.js']) {
  const src = fs.readFileSync(root + '/src/matchday/' + f, 'utf8');
  assert.ok(!/window\./.test(src), 'window.* leak in src/matchday/' + f);
}

// Illegal actions throw in both, with identical messages and no side effects.
twin('illegal surge', states.opening, { type: 'ACTIVATE_POWER_SURGE' },
  { host: ENGINE, throws: /Illegal Live Matchday action ACTIVATE_POWER_SURGE/ });
twin('illegal unknown', states.opening, { type: 'NOPE' },
  { host: ENGINE, throws: /Illegal Live Matchday action NOPE/ });
assert.strictEqual(JSON.stringify(slice.dispatch(null)),
  JSON.stringify({ ok: false, error: 'Invalid Live Matchday action.' }));

// GameHost normalisation: illegal becomes rejection, never throws.
const rej = slice.hostDispatch({ type: 'ACTIVATE_POWER_SURGE' },
  { state: states.opening, GCC: {}, GCC8: {} });
assert.strictEqual(rej.ok, false);
assert.match(rej.error, /Illegal Live Matchday action/);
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
