"""v10.47 Phase 6 slice 3: GameHost boundary."""
import http.server
import json
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'releases' / 'playable' / 'GCC-Unified-10.47.html'
URL = 'file://' + str(GAME)
SAVE = json.loads((ROOT / 'tests' / 'fixtures' / 'sav.json').read_text(
    encoding='utf-8'))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                          args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.wait_for_function(
        "window.GCCGameHost && window.GCC8 && "
        "window.GCC8._gameHost1047_dispatch && "
        "window.GCC8._gameHost1047_render")
    out = page.evaluate("""() => {
      const h = window.GCCGameHost;
      const events = [];
      window.__hostEvents = events;
      window.__hostUnsub = h.subscribe(e => events.push(e));
      let threw = false;
      try { h.subscribe('nope'); } catch (_) { threw = true; }
      const base = {
        frozen: Object.isFrozen(h),
        routes: h.routes(),
        alias: h.resolveRoute('dynasty'),
        hasSeason: h.hasRoute('season'),
        hasProto: h.hasRoute('constructor'),
        current: h.currentRoute(),
        unknownVm: h.getViewModel('nope'),
        unknownDispatch: h.dispatch('nope', {type: 'X'}),
        invalidAction: h.dispatch('season', 'nope'),
        objectUnknown: h.dispatch({type: 'X', route: 'nope'}),
        subscribeThrew: threw,
      };
      // Object form dispatch(action, context): the supplied full
      // engine bundle must reach the dispatcher, not the live career.
      const calls = [];
      const fake = {
        GCC: {},
        GCC8: {dispatch: cmd => calls.push(cmd), render: () => {}},
        state: {},
      };
      base.stateForwarded = h.dispatch(
        {type: 'NEW_CAREER', route: 'title'}, fake);
      base.stateCalls = calls;
      base.stateDialog = fake.state.confirmationsGuides?.dialogType;
      base.routeAfterStateDispatch = h.currentRoute();
      // Strict bundle contract: full {state, GCC, GCC8} bundles are
      // passed through as-is (never mutating live state).
      const liveFilter =
        window.GCC?.state?.signingWindow?.activeFilter ?? null;
      const snap = {signingWindow: {activeFilter: 'all', wireEntries: []}};
      const fullBundle1 = {state: snap, GCC: {}, GCC8: {}};
      base.fullBundle1Dispatch = h.dispatch('signingWindow',
        {type: 'SET_WIRE_FILTER', filter: 'signed'}, fullBundle1);
      base.fullBundle1Filter = snap.signingWindow.activeFilter;
      const snap2 = {signingWindow: {activeFilter: 'all', wireEntries: []}};
      const fullBundle2 = {state: snap2, GCC: {}, GCC8: {}};
      base.fullBundle2Dispatch = h.dispatch(
        {type: 'SET_WIRE_FILTER', route: 'signingWindow',
         filter: 'declined'}, fullBundle2);
      base.fullBundle2Filter = snap2.signingWindow.activeFilter;
      base.liveFilterUnchanged =
        (window.GCC?.state?.signingWindow?.activeFilter ?? null) ===
        liveFilter;
      base.snapshotVmFilter = h.getViewModel('signingWindow', snap)
        ?.activeFilter;
      // Inherited bundle members (state/GCC/GCC8 on prototype) count
      // and must be forwarded without copying or stubbing.
      const inheritedCalls = [];
      const proto = {
        GCC: {},
        GCC8: {dispatch: cmd => inheritedCalls.push(cmd), render: () => {}},
      };
      const inheritedBundle = Object.assign(Object.create(proto), {state: {}});
      base.inheritedDispatch = h.dispatch(
        'title', {type: 'NEW_CAREER'}, inheritedBundle);
      base.inheritedCalls = inheritedCalls;
      // Hook receiver preservation: applySeasonHubAction mutating
      // this.state must update the caller's exact bundle object.
      const hookBundle = {
        GCC: {},
        GCC8: {dispatch: () => true, render: () => {}},
        state: {year: 2008, version: 1, fullSchedule: [], fixtures: [],
                round: 1, clubs: {}, xi: []},
        applySeasonHubAction(action) {
          this.state = {version: 2, action: action.type};
        },
      };
      base.hookDispatch = h.dispatch(
        'season', {type: 'SELECT_TAB', tab: 'overview'}, hookBundle);
      base.hookStateAfter = hookBundle.state;
      // Anything other than undefined or a full {state, GCC, GCC8}
      // bundle must be rejected with {ok:false, error} and change nothing.
      const rawSnap = {signingWindow: {activeFilter: 'all', wireEntries: []}};
      const nullStateCtx = {
        state: null,
        signingWindow: {activeFilter: 'all'},
      };
      const emptyCtx = {};
      const liveTitleCalls = [];
      const origLiveDispatch = window.GCC8.dispatch;
      const liveDialogBefore =
        window.GCC?.state?.confirmationsGuides?.dialogType ?? null;
      try {
        window.GCC8.dispatch = function (cmd, args) {
          liveTitleCalls.push(cmd);
          return origLiveDispatch.apply(this, arguments);
        };
        base.rejectedNull = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'}, null);
        base.rejectedEmptyTitle = h.dispatch(
          'title', {type: 'NEW_CAREER'}, emptyCtx);
        base.rejectedArray = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'}, []);
        base.rejectedRawSnap = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'},
          rawSnap);
        base.rejectedNullState = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'},
          nullStateCtx);
        base.rejectedGccNull = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'},
          {state: {}, GCC: null, GCC8: {}});
        base.rejectedGccUndef = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'},
          {state: {}, GCC: undefined, GCC8: {}});
        base.rejectedGcc8Null = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'},
          {state: {}, GCC: {}, GCC8: null});
        base.rejectedGcc8Undef = h.dispatch(
          'signingWindow', {type: 'SET_WIRE_FILTER', filter: 'signed'},
          {state: {}, GCC: {}, GCC8: undefined});
      } finally {
        window.GCC8.dispatch = origLiveDispatch;
      }
      base.rejectedLiveFilterUnchanged =
        (window.GCC?.state?.signingWindow?.activeFilter ?? null) ===
        liveFilter;
      base.rejectedRawSnapUnchanged =
        rawSnap.signingWindow.activeFilter === 'all';
      base.rejectedNullStateUnchanged =
        nullStateCtx.state === null &&
        nullStateCtx.signingWindow.activeFilter === 'all';
      base.rejectedEmptyUnchanged = Object.keys(emptyCtx).length === 0;
      base.rejectedLiveCalls = liveTitleCalls;
      base.rejectedLiveDialogUnchanged =
        (window.GCC?.state?.confirmationsGuides?.dialogType ?? null) ===
        liveDialogBefore;
      // A throwing dispatcher is a rejection, not an exception.
      const boom = {
        GCC: {},
        GCC8: {dispatch: () => { throw new Error('boom'); },
               render: () => {}},
        state: {},
      };
      base.throwingDispatch = h.dispatch(
        {type: 'NEW_CAREER', route: 'title'}, boom);
      // false / undefined / {ok:false} results normalise to
      // {ok:false, error}, preserving an existing error message.
      const title = window.GCCEarlyScreens.title;
      const origTitle = title.dispatchTitleAction;
      try {
        title.dispatchTitleAction = () => false;
        base.falseResult = h.dispatch('title', {type: 'X'});
        title.dispatchTitleAction = () => undefined;
        base.undefinedResult = h.dispatch('title', {type: 'X'});
        title.dispatchTitleAction = () => ({ok: false, error: 'nope-err'});
        base.preservedError = h.dispatch('title', {type: 'X'});
      } finally {
        title.dispatchTitleAction = origTitle;
      }
      // Bridge unavailable: still {ok:false} plus a failed event.
      const desc = Object.getOwnPropertyDescriptor(window, 'GCCRoutes');
      try {
        Object.defineProperty(window, 'GCCRoutes',
          {configurable: true, value: undefined});
        base.bridgeUnavailable = h.dispatch({type: 'X', route: 'title'});
      } finally {
        Object.defineProperty(window, 'GCCRoutes', desc);
      }
      return base;
    }""")
    assert out['frozen'] and len(out['routes']) == 15, out
    assert out['alias'] == 'season' and out['hasSeason'], out
    assert out['hasProto'] is False and out['current'] == 'title', out
    assert out['unknownVm'] is None, out
    assert out['unknownDispatch']['ok'] is False, out
    assert out['invalidAction']['ok'] is False, out
    assert out['objectUnknown']['ok'] is False, out
    assert out['subscribeThrew'] is True, out
    assert out['stateForwarded']['ok'] is True, out
    assert out['stateCalls'] == ['play'], out
    assert out['stateDialog'] == 'career-choice', out
    assert out['routeAfterStateDispatch'] == 'title', out
    assert out['fullBundle1Dispatch']['ok'] is True, out
    assert out['fullBundle1Filter'] == 'signed', out
    assert out['fullBundle2Dispatch']['ok'] is True, out
    assert out['fullBundle2Filter'] == 'declined', out
    assert out['liveFilterUnchanged'] is True, out
    assert out['snapshotVmFilter'] == 'signed', out
    assert out['inheritedDispatch']['ok'] is True, out
    assert out['inheritedCalls'] == ['play'], out
    assert out['hookDispatch']['ok'] is True, out
    assert out['hookStateAfter'] == {'version': 2, 'action': 'SELECT_TAB'}, out
    for key in (
        'rejectedNull', 'rejectedEmptyTitle', 'rejectedArray',
        'rejectedRawSnap', 'rejectedNullState',
        'rejectedGccNull', 'rejectedGccUndef',
        'rejectedGcc8Null', 'rejectedGcc8Undef',
    ):
        assert out[key]['ok'] is False and out[key]['error'], (key, out[key])
    assert out['rejectedLiveFilterUnchanged'] is True, out
    assert out['rejectedRawSnapUnchanged'] is True, out
    assert out['rejectedNullStateUnchanged'] is True, out
    assert out['rejectedEmptyUnchanged'] is True, out
    assert out['rejectedLiveCalls'] == [], out
    assert out['rejectedLiveDialogUnchanged'] is True, out
    assert out['throwingDispatch'] == {'ok': False, 'error': 'boom'}, out
    assert out['falseResult']['ok'] is False and out['falseResult']['error'], out
    assert out['undefinedResult']['ok'] is False, out
    assert out['undefinedResult']['error'], out
    assert out['preservedError'] == {'ok': False, 'error': 'nope-err'}, out
    assert out['bridgeUnavailable']['ok'] is False, out
    assert 'bridge unavailable' in out['bridgeUnavailable']['error'], out
    # Real host navigation emits a route event through the boundary,
    # with no manual sync() and no direct GCCRoutes access.
    page.get_by_role('button', name='New career').first.click(timeout=10000)
    page.get_by_role('button', name='Meet the franchises').first.click(
        timeout=10000)
    page.wait_for_function(
        "window.GCCGameHost.currentRoute() === 'chooseClub'", timeout=10000)
    events = page.evaluate("window.__hostEvents")
    route_events = [e for e in events if e['type'] == 'route']
    assert route_events and route_events[-1]['route'] == 'chooseClub', events
    assert route_events[-1]['previous'] in ('title', None), events
    action_events = [e for e in events if e['type'] == 'action']
    # Invalid action 'nope' still emits a failed event.
    assert action_events[1]['action'] == 'nope' and not action_events[1]['ok']
    # Every host dispatch emits one action event, rejected or not:
    # unknown, invalid, object-unknown, bundle-forwarded (ok),
    # full-bundle-1 (ok), full-bundle-2 (ok), inherited-bundle (ok),
    # hook-receiver (ok), 9 rejected invalid contexts,
    # throwing, false, undefined, preserved-error, bridge-down.
    assert [e['ok'] for e in action_events] == [
        False, False, False,
        True, True, True, True, True,
        False, False, False, False, False, False, False, False, False,
        False, False, False, False, False,
    ], events
    # Unsubscribe is idempotent and stops further events.
    page.evaluate("""() => {
      window.__hostUnsub();
      window.__hostUnsub();
      window.__hostCount = window.__hostEvents.length;
      window.GCCGameHost.dispatch('nope', {type: 'Y'});
    }""")
    page.wait_for_timeout(300)
    after = page.evaluate(
        "({n: window.__hostEvents.length, was: window.__hostCount})")
    assert after['n'] == after['was'], after
    # Host pin: reassignment cannot replace the boundary.
    pinned = page.evaluate("""() => {
      try { window.GCCGameHost = {hacked: true}; } catch (_) {}
      return Boolean(window.GCCGameHost.routes);
    }""")
    assert pinned is True
    # Live Playing XI CANCEL_SWAP with omitted context must clear the
    # engine's pendingSwapIn when the live team view is active.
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
            self.wfile.write(GAME.read_bytes())

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        live_page = b.new_page(viewport={'width': 1280, 'height': 900})
        live_page.on('pageerror', lambda e: errs.append(str(e)))
        live_page.goto(f'http://127.0.0.1:{srv.server_port}/',
                       wait_until='domcontentloaded')
        live_page.evaluate("""values => {
          localStorage.clear();
          for (const [k, v] of Object.entries(values)) {
            if (k !== 'gcc-active-tab') localStorage.setItem(k, v);
          }
        }""", SAVE)
        live_page.reload(wait_until='domcontentloaded')
        live_page.wait_for_function(
            "window.GCCGameHost && window.GCC8 && "
            "window.GCC8._gameHost1047_dispatch")
        live_page.get_by_role('button', name='Continue career',
                              exact=True).click()
        live_page.wait_for_function("() => GCC8.ui.view === 'season'")
        live_page.evaluate("() => GCC8.dispatch('editXI')")
        live_page.wait_for_selector('#gcc-playing-xi')
        swap_res = live_page.evaluate("""() => {
          const s = GCC.state;
          const bench = s.teams[s.userClub.abbr]
            .filter(id => !s.xi.includes(id));
          const started = GCC8.dispatch('swapIn', [bench[0]]);
          const before = s.pendingSwapIn;
          const res = GCCGameHost.dispatch('team', {type: 'CANCEL_SWAP'});
          const after = s.pendingSwapIn;
          return {started, before, res, after};
        }""")
        assert swap_res['started'] is True, swap_res
        assert swap_res['before'] is not None, swap_res
        assert swap_res['res']['ok'] is True, swap_res
        assert swap_res['after'] is None, swap_res
        live_page.close()
    finally:
        srv.shutdown()
    assert not errs, errs
    b.close()
print('phase6_1047 OK', out['routes'])
