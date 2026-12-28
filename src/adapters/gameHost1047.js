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
      if (!b) return { ok: false, error: 'GameHost bridge unavailable' };
      var route = routeOrAction;
      var act = action;
      if (routeOrAction && typeof routeOrAction === 'object') {
        act = routeOrAction;
        route = act.route == null ? b.lastRoute : act.route;
      }
      if (!act || typeof act !== 'object' || Array.isArray(act)) {
        return { ok: false, error: 'Invalid action' };
      }
      if (route == null) return { ok: false, error: 'No route for action' };
      var result = b.dispatch(route, act, state);
      notify({
        type: 'action',
        route: b.resolveRoute(route),
        action: act,
        ok: Boolean(result && result.ok !== false)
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
