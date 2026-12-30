"""v10.51 Finals adapter live-context guard.

Run against 10.50 first to show the failure, then against 10.51:
- getViewModel() and getViewModel(live state) return the live view-model;
  a cloned/non-live state returns status 'error', errorCode
  'NON_LIVE_STATE' and an errorMessage (direct and through GameHost).
- dispatch(action, context) with no context keeps working live.
- A context must reference the live state, GCC and GCC8 (plus live
  GCCScorecards when supplied). Cloned/partly/mixed/non-object contexts
  are rejected with {ok:false, error} without calling the engine or
  changing live state/save.
- An all-live bundle dispatches normally.
"""
import http.server
import json
import os
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    ROOT / 'releases' / 'playable' / 'GCC-Unified-10.51.html')
SAVE = json.loads((ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(
    encoding='utf-8'))
HTML = GAME.read_bytes()


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != '/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(HTML)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:' + str(srv.server_port) + '/'

try:
    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=os.environ.get('CHROMIUM'),
            args=['--no-sandbox'])
        page = b.new_page(viewport={'width': 1280, 'height': 900})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(url, wait_until='domcontentloaded')
        page.evaluate("""values => {
          localStorage.clear();
          for (const [k, v] of Object.entries(values)) {
            if (k !== 'gcc-active-tab') localStorage.setItem(k, v);
          }
        }""", SAVE)
        page.reload(wait_until='domcontentloaded')
        page.wait_for_function(
            "() => { const r = window.GCC8?.read;"
            "if (r?.storageReady && !r.storageReady()) return false;"
            "const b = [...document.querySelectorAll('button')].find(x =>"
            "x.innerText.trim().toLowerCase().startsWith('continue career'));"
            "return !!b && !b.disabled && window.GCCGameHost; }",
            timeout=15000)
        page.evaluate(
            "() => [...document.querySelectorAll('button')].find(x =>"
            "x.innerText.trim().toLowerCase().startsWith('continue career'))"
            ".click()")
        page.wait_for_function("() => GCC8.ui.view === 'season'", timeout=15000)
        page.evaluate("() => { GCC8.dispatch('postSeason'); }")
        page.wait_for_function(
            "() => GCC8.ui.view === 'finals' && "
            "GCC.state.finals?.stage === 'ready'", timeout=15000)
        page.evaluate("() => { GCC8.dispatch('simulateFinals'); }")
        page.wait_for_function(
            "() => GCC.state.finals?.stage === 'semis'", timeout=15000)
        page.evaluate("() => { GCC8.dispatch('matchSkip'); }")
        page.wait_for_function(
            "() => GCC8.ui.view === 'finals' && "
            "GCC.state.finals?.stage === 'semis' && !GCC8.ui.modal",
            timeout=15000)
        page.wait_for_timeout(300)

        out = page.evaluate("""() => {
          const result = {};
          const liveStateBefore = JSON.stringify(GCC.state);
          const liveSaveBefore = localStorage.getItem('gcc-save-v10');
          const clonedState = JSON.parse(JSON.stringify(GCC.state));
          const clonedBefore = JSON.stringify(clonedState);
          const liveVm = window.GCCFinals.getViewModel();
          const hostLiveVm = window.GCCGameHost.getViewModel('finals');
          result.live = {
            status: liveVm.status,
            stage: liveVm.stage,
            primary: liveVm.primaryAction.action.type,
          };
          result.hostLiveMatches =
            JSON.stringify(hostLiveVm) === JSON.stringify(liveVm);
          result.suppliedLiveMatches =
            JSON.stringify(window.GCCFinals.getViewModel(GCC.state)) ===
            JSON.stringify(liveVm);
          result.hostSuppliedLiveMatches =
            JSON.stringify(window.GCCGameHost.getViewModel(
              'finals', GCC.state)) === JSON.stringify(liveVm);
          result.clonedVm = window.GCCFinals.getViewModel(clonedState);
          result.hostClonedVm =
            window.GCCGameHost.getViewModel('finals', clonedState);

          const liveCalls = [];
          const scoreCalls = [];
          const origDispatch = GCC8.dispatch;
          const origScoreDispatch = GCCScorecards.dispatch;
          GCC8.dispatch = function (...args) {
            liveCalls.push(args[0]);
            return origDispatch.apply(this, args);
          };
          GCCScorecards.dispatch = function (...args) {
            scoreCalls.push(args[0]);
            return origScoreDispatch.apply(this, args);
          };
          try {
            const action = {type: 'ADVANCE_FINALS'};
            const cases = [
              ['rawClone', clonedState],
              ['nullContext', null],
              ['arrayContext', []],
              ['emptyContext', {}],
              ['cloneOnly', {state: clonedState}],
              ['cloneWithLiveGlobals',
                {state: clonedState, GCC: window.GCC, GCC8: window.GCC8}],
              ['cloneNonLiveAll',
                {state: clonedState, GCC: {}, GCC8: {}}],
              ['liveStateFakeGCC',
                {state: GCC.state, GCC: {}, GCC8: window.GCC8}],
              ['liveStateFakeGCC8',
                {state: GCC.state, GCC: window.GCC, GCC8: {}}],
              ['liveStateNullGCC8',
                {state: GCC.state, GCC: window.GCC, GCC8: null}],
              ['liveWithNonLiveScorecards',
                {state: GCC.state, GCC: window.GCC, GCC8: window.GCC8,
                 GCCScorecards: {}}],
              ['missingState',
                {GCC: window.GCC, GCC8: window.GCC8}],
            ];
            result.rejected = cases.map(([label, ctx]) => ({
              label,
              res: window.GCCFinals.dispatch(action, ctx),
            }));
            const scoreAction = {
              type: 'OPEN_SCORECARD',
              matchId: liveVm.bracket[0].matchId,
            };
            result.nonLiveScorecard = window.GCCFinals.dispatch(
              scoreAction,
              {state: GCC.state, GCC: window.GCC, GCC8: window.GCC8,
               GCCScorecards: {dispatch: () => ({ok: true})}});
            result.bridgeBad = window.GCCRoutes.dispatch(
              'finals', action, clonedState);
            result.hostBad = window.GCCGameHost.dispatch(
              'finals', action,
              {state: clonedState, GCC: window.GCC, GCC8: window.GCC8});

            result.liveCallsAfterReject = liveCalls.slice();
            result.scoreCallsAfterReject = scoreCalls.slice();
            result.stateSameAfterReject =
              JSON.stringify(GCC.state) === liveStateBefore;
            result.saveSameAfterReject =
              localStorage.getItem('gcc-save-v10') === liveSaveBefore;
            result.cloneUnchanged =
              JSON.stringify(clonedState) === clonedBefore;

            const liveBundle = {
              state: GCC.state,
              GCC: window.GCC,
              GCC8: window.GCC8,
              GCCScorecards: window.GCCScorecards,
            };
            result.allLiveAdvance = window.GCCFinals.dispatch(
              {type: 'ADVANCE_FINALS'}, liveBundle);
            result.liveCallsAfterBundle = liveCalls.slice();
            result.stageAfterBundle = GCC.state.finals?.stage;
            const afterBundleVm = window.GCCFinals.getViewModel();
            result.actionAfterBundle = afterBundleVm.primaryAction.action;

            result.noContextPlay = window.GCCFinals.dispatch(
              {type: 'PLAY_FINALS', stage: 'gf-ready'});
            result.liveCallsAfterNoContext = liveCalls.slice();
            result.stageAfterNoContext = GCC.state.finals?.stage;
          } finally {
            GCC8.dispatch = origDispatch;
            GCCScorecards.dispatch = origScoreDispatch;
          }
          return result;
        }""")
        page.wait_for_timeout(300)

        assert out['live'] == {
            'status': 'ready',
            'stage': 'semis',
            'primary': 'ADVANCE_FINALS',
        }, out
        assert out['hostLiveMatches'] is True, out
        assert out['suppliedLiveMatches'] is True, out
        assert out['hostSuppliedLiveMatches'] is True, out
        for key in ('clonedVm', 'hostClonedVm'):
            vm = out[key]
            assert vm.get('status') == 'error', (
                'non-live state accepted instead of NON_LIVE_STATE', key, vm)
            assert vm.get('errorCode') == 'NON_LIVE_STATE', (key, vm)
            assert isinstance(vm.get('errorMessage'), str) and vm[
                'errorMessage'], (key, vm)
        for row in out['rejected']:
            res = row['res']
            assert res.get('ok') is False and res.get('error'), (
                'non-live dispatch context accepted', row)
        assert out['nonLiveScorecard'].get('ok') is False, out
        assert out['nonLiveScorecard'].get('error'), out
        assert out['bridgeBad'].get('ok') is False, out
        assert out['bridgeBad'].get('error'), out
        assert out['hostBad'].get('ok') is False, out
        assert out['hostBad'].get('error'), out
        assert out['liveCallsAfterReject'] == [], out
        assert out['scoreCallsAfterReject'] == [], out
        assert out['stateSameAfterReject'] is True, out
        assert out['saveSameAfterReject'] is True, out
        assert out['cloneUnchanged'] is True, out

        assert out['allLiveAdvance'] == {'ok': True}, out
        assert out['liveCallsAfterBundle'] == ['advanceFinals'], out
        assert out['stageAfterBundle'] == 'gf-ready', out
        assert out['actionAfterBundle'] == {
            'type': 'PLAY_FINALS', 'stage': 'gf-ready'}, out
        assert out['noContextPlay'] == {'ok': True}, out
        assert out['liveCallsAfterNoContext'] == [
            'advanceFinals', 'simulateFinals'], out
        assert out['stageAfterNoContext'] == 'done', out
        assert not errors, errors
        b.close()
finally:
    srv.shutdown()

print('finals1051 OK')
