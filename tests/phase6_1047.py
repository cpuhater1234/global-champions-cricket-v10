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
      return {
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
    }""")
    assert out['frozen'] and len(out['routes']) == 15, out
    assert out['alias'] == 'season' and out['hasSeason'], out
    assert out['hasProto'] is False and out['current'] == 'title', out
    assert out['unknownVm'] is None, out
    assert out['unknownDispatch']['ok'] is False, out
    assert out['invalidAction']['ok'] is False, out
    assert out['objectUnknown']['ok'] is False, out
    assert out['subscribeThrew'] is True, out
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
    assert len(action_events) == 2, events  # the two rejected dispatches
    assert all(e['ok'] is False for e in action_events), events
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
