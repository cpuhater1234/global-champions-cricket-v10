"""v10.47 Phase 6 slice 3: GameHost boundary."""
import os
from playwright.sync_api import sync_playwright

URL = 'file://' + os.path.abspath('releases/playable/GCC-Unified-10.47.html')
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
      // Object form dispatch(action, context): the supplied
      // engine bundle must reach the dispatcher, not the live
      // career.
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
      // Representation contract: a raw snapshot (the shape
      // getViewModel reads) is wrapped as {state: snapshot} for
      // dispatch, so it changes the snapshot, never live state;
      // an explicit {state: snapshot} bundle forwards as-is.
      const liveFilter =
        window.GCC?.state?.signingWindow?.activeFilter ?? null;
      const snap = {signingWindow: {activeFilter: 'all', wireEntries: []}};
      base.rawSnapshotDispatch = h.dispatch('signingWindow',
        {type: 'SET_WIRE_FILTER', filter: 'signed'}, snap);
      base.rawSnapshotFilter = snap.signingWindow.activeFilter;
      const snap2 = {signingWindow: {activeFilter: 'all', wireEntries: []}};
      base.bundleDispatch = h.dispatch(
        {type: 'SET_WIRE_FILTER', route: 'signingWindow',
         filter: 'declined'}, {state: snap2});
      base.bundleFilter = snap2.signingWindow.activeFilter;
      base.liveFilterUnchanged =
        (window.GCC?.state?.signingWindow?.activeFilter ?? null) ===
        liveFilter;
      base.snapshotVmFilter = h.getViewModel('signingWindow', snap)
        ?.activeFilter;
      // Supplied bundle with state: null must never fall back to live
      // window.GCC.state.
      const nullStateCtx = {
        state: null,
        signingWindow: {activeFilter: 'all'},
      };
      base.nullStateDispatch = h.dispatch(
        'signingWindow',
        {type: 'SET_WIRE_FILTER', filter: 'signed'},
        nullStateCtx);
      base.nullStateLiveUnchanged =
        (window.GCC?.state?.signingWindow?.activeFilter ?? null) ===
        liveFilter;
      base.nullStateArgUnchanged =
        nullStateCtx.state === null &&
        nullStateCtx.signingWindow.activeFilter === 'all';
      // Supplied empty context {} must never fall back to live
      // GCC/GCC8/state (dispatching NEW_CAREER must not call live
      // GCC8.dispatch('play')).
      const liveTitleCalls = [];
      const origLiveDispatch = window.GCC8.dispatch;
      const liveDialogBefore =
        window.GCC?.state?.confirmationsGuides?.dialogType ?? null;
      const emptyCtx = {};
      try {
        window.GCC8.dispatch = function (cmd, args) {
          liveTitleCalls.push(cmd);
          return origLiveDispatch.apply(this, arguments);
        };
        base.emptyCtxTitleDispatch = h.dispatch(
          'title', {type: 'NEW_CAREER'}, emptyCtx);
      } finally {
        window.GCC8.dispatch = origLiveDispatch;
      }
      base.emptyCtxLiveCalls = liveTitleCalls;
      base.emptyCtxLiveDialogUnchanged =
        (window.GCC?.state?.confirmationsGuides?.dialogType ?? null) ===
        liveDialogBefore;
      base.emptyCtxArgUnchanged = Object.keys(emptyCtx).length === 0;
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
    assert out['rawSnapshotDispatch']['ok'] is True, out
    assert out['rawSnapshotFilter'] == 'signed', out
    assert out['bundleDispatch']['ok'] is True, out
    assert out['bundleFilter'] == 'declined', out
    assert out['liveFilterUnchanged'] is True, out
    assert out['snapshotVmFilter'] == 'signed', out
    assert out['nullStateLiveUnchanged'] is True, out
    assert out['nullStateArgUnchanged'] is True, out
    assert out['emptyCtxTitleDispatch']['ok'] is False, out
    assert out['emptyCtxLiveCalls'] == [], out
    assert out['emptyCtxLiveDialogUnchanged'] is True, out
    assert out['emptyCtxArgUnchanged'] is True, out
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
    # Every host dispatch emits one action event, rejected or not:
    # unknown, invalid, object-unknown, bundle-forwarded (ok),
    # raw-snapshot (ok), explicit bundle (ok), null-state bundle (ok),
    # empty-ctx title NEW_CAREER (rejected), throwing, false,
    # undefined, preserved-error, bridge-down.
    assert [e['ok'] for e in action_events] == [
        False, False, False, True, True, True, True, False,
        False, False, False, False, False], events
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
    assert not errs, errs
    b.close()
print('phase6_1047 OK', out['routes'])
