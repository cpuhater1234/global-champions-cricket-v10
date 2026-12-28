/* Phase 6 slice 3: GameHost boundary (first safe extraction).
   One frozen host object screens/tests can depend on instead of
   reaching into window globals: routes/view-models/actions delegate
   to the route registry bridge (GCCRoutes, slice 1); route-change
   events are observed from the legacy host (GCC8.render/dispatch)
   after the bridge has synced. No game rules, state or save access
   live here -- the engine still owns truth. */
(function () {
  var listeners = new Set();
  function bridge() {
    return (typeof window !== 'undefined' && window.GCCRoutes) || null;
  }
  function notify(event) {
    listeners.forEach(function (fn) {
      try { fn(event); } catch (_) { /* listener faults stay local */ }
    });
  }
  /* Strict dispatch context rule:
     - undefined: dispatch against the live game.
     - non-array object whose state, GCC and GCC8 properties are each
       non-null non-array objects (inherited members count): pass that
       exact object through with no copies or stubs.
     - anything else: reject without touching live state. */
  function isNonNullObject(v) {
    return v !== null && typeof v === 'object' && !Array.isArray(v);
  }
  function isValidBundle(supplied) {
    return isNonNullObject(supplied) &&
      isNonNullObject(supplied.state) &&
      isNonNullObject(supplied.GCC) &&
      isNonNullObject(supplied.GCC8);
  }
  var api = {
    routes: function () {
      var b = bridge();
      return b ? b.list() : [];
    },
    resolveRoute: function (route) {
      var b = bridge();
      return b ? b.resolveRoute(route) : null;
    },
    hasRoute: function (route) {
      var b = bridge();
      return b ? b.has(route) : false;
    },
    currentRoute: function () {
      var b = bridge();
      return b ? b.lastRoute : null;
    },
    getViewModel: function (route, state) {
      var b = bridge();
      if (!b) return null;
      var target = route == null ? b.lastRoute : route;
      if (target == null) return null;
      return b.getViewModel(target, state);
    },
    dispatch: function (routeOrAction, action, state) {
      var b = bridge();
      var route = routeOrAction;
      var act = action;
      var suppliedState = state;
      if (routeOrAction && typeof routeOrAction === 'object') {
        /* Object form is dispatch(action, context?): the second
           argument is the supplied engine bundle, not an action. */
        act = routeOrAction;
        suppliedState = action;
        route = act.route == null ? (b && b.lastRoute) : act.route;
      }
      function fail(error) {
        var result = { ok: false, error: error };
        notify({
          type: 'action',
          route: b ? b.resolveRoute(route) : null,
          action: act,
          ok: false
        });
        return result;
      }
      if (!b) return fail('GameHost bridge unavailable');
      if (!act || typeof act !== 'object' || Array.isArray(act)) {
        return fail('Invalid action');
      }
      if (route == null) return fail('No route for action');
      if (suppliedState !== undefined && !isValidBundle(suppliedState)) {
        return fail('Invalid dispatch context');
      }
      var resolvedRoute = b.resolveRoute(route);
      var callContext = suppliedState;
      /* When no context is supplied while the live Playing XI view is
         active, pass live: true so Playing XI actions (CANCEL_SWAP,
         BEGIN_SWAP, REPLACE_XI, etc.) run through dispatchLive and
         update the engine's real state instead of teamRoom shadows. */
      if (callContext === undefined && resolvedRoute === 'team') {
        var g = (typeof window !== 'undefined' && window.GCC) || null;
        var g8 = (typeof window !== 'undefined' && window.GCC8) || null;
        if (g && isNonNullObject(g.state) && g8 &&
            typeof g8.dispatch === 'function' && g8.ui &&
            g8.ui.view === 'team') {
          callContext = { GCC: g, GCC8: g8, state: g.state, live: true };
        }
      }
      var raw;
      try {
        raw = b.dispatch(route, act, callContext);
      } catch (err) {
        return fail(err && err.message ? String(err.message) : String(err));
      }
      /* Normalise dispatcher results to the contract shape:
         false/undefined/non-object and {ok:false} are rejections,
         never raw successes. */
      var result;
      if (raw && typeof raw === 'object' && !Array.isArray(raw)) {
        if (raw.ok === false) {
          result = Object.assign({}, raw, {
            ok: false,
            error: raw.error != null ? String(raw.error) : 'Action rejected'
          });
        } else {
          result = Object.assign({}, raw, { ok: true });
        }
      } else {
        result = { ok: false, error: 'Action rejected' };
      }
      notify({
        type: 'action',
        route: b.resolveRoute(route),
        action: act,
        ok: result.ok
      });
      return result;
    },
    subscribe: function (listener) {
      if (typeof listener !== 'function') {
        throw new TypeError('GameHost.subscribe requires a function');
      }
      listeners.add(listener);
      var active = true;
      return function unsubscribe() {
        if (!active) return;
        active = false;
        listeners.delete(listener);
      };
    }
  };
  Object.freeze(api);
  try {
    Object.defineProperty(window, 'GCCGameHost', {
      configurable: true,
      get: function () { return api; },
      set: function () {}
    });
  } catch (_) { window.GCCGameHost = api; }
  /* Observe host navigation for route events. Wrap only after the
     route bridge has wrapped GCC8, so lastRoute is already synced
     when this outer wrapper reads it. */
  function wrap() {
    var g8 = window.GCC8;
    if (!g8 || typeof g8 !== 'object') return false;
    var done = true;
    ['render', 'dispatch'].forEach(function (name) {
      var flag = '_gameHost1047_' + name;
      var bridgeFlag = '_routeBridge1045_' + name;
      if (typeof g8[name] !== 'function' || !g8[bridgeFlag]) {
        done = false;
        return;
      }
      if (g8[flag]) return;
      var orig = g8[name];
      g8[name] = function () {
        var before = api.currentRoute();
        var out = orig.apply(this, arguments);
        var after = api.currentRoute();
        if (after && after !== before) {
          notify({ type: 'route', route: after, previous: before });
        }
        return out;
      };
      g8[flag] = true;
    });
    return done;
  }
  if (!wrap()) {
    var ticks = 0;
    var timer = setInterval(function () {
      ticks += 1;
      if (wrap() || ticks >= 200) clearInterval(timer);
    }, 50);
  }
})();
