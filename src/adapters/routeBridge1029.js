(function () {
  const ROUTE_MAP = {
    home: 'title',
    story: 'title',
    leagueDraw: 'chooseClub',
    clubs: 'chooseClub',
    recruit: 'signingWindow',
    dynasty: 'season',
  };
  const ROUTES = {
    title: () => window.GCCEarlyScreens?.title,
    chooseClub: () => window.GCCEarlyScreens?.chooseClub,
    signingWindow: () => window.GCCEarlyScreens?.signingWindow,
    offseason: () => window.GCCOffseason,
    draft: () => window.GCCDraft,
    season: () => window.GCCSeasonHub,
    team: () => window.GCCPlayingXI,
    match: () => window.GCCLiveMatchday,
    result: () => window.GCCMatchResult,
    finals: () => window.GCCFinals,
    legacy: () => window.GCCCareerFinale,
    dossier: () => window.GCCPlayerDossier,
    scorecard: () => window.GCCFullScorecardAdapter || window.GCCScorecards,
    trade: () => window.GCCTradePreMatch,
    dialogs: () => window.GCCConfirmationsGuides,
  };
  function normalizeRoute(raw) {
    if (typeof raw !== 'string') return null;
    const trimmed = raw.trim();
    if (!trimmed || trimmed.startsWith('{') || trimmed.startsWith('[') || trimmed.length > 40) {
      return null;
    }
    if (!/^[a-zA-Z0-9_-]+$/.test(trimmed)) return null;
    return ROUTE_MAP[trimmed] || trimmed;
  }
  function resolveModule(route) {
    const key = normalizeRoute(route);
    const getter = key ? ROUTES[key] : null;
    return typeof getter === 'function' ? getter() : null;
  }
  function getCurrentRawRoute() {
    if (typeof window === 'undefined') return null;
    const v = window.GCC8?.ui?.view;
    if (typeof v === 'string' && v.trim()) return v.trim();
    const tab = window.GCC?.state?.activeTab;
    if (typeof tab === 'string') return tab.trim();
    return null;
  }
  function findModelBuilder(mod) {
    if (!mod || typeof mod !== 'object') return null;
    if (typeof mod.getViewModel === 'function') return mod.getViewModel.bind(mod);
    const key = Object.keys(mod).find(
      (k) => /^build.+ViewModel$/.test(k) && typeof mod[k] === 'function'
    );
    return key ? mod[key].bind(mod) : null;
  }
  function findDispatcher(mod) {
    if (!mod || typeof mod !== 'object') return null;
    if (typeof mod.dispatch === 'function') return mod.dispatch.bind(mod);
    const key = Object.keys(mod).find(
      (k) => /^dispatch.+Action$/.test(k) && typeof mod[k] === 'function'
    );
    return key ? mod[key].bind(mod) : null;
  }
  let _lastRoute = null;
  let _lastViewModel = null;
  const GCCRoutes = {
    list() {
      return Object.keys(ROUTES);
    },
    resolveRoute: normalizeRoute,
    has(route) {
      return Boolean(resolveModule(route));
    },
    getViewModel(route, state) {
      const mod = resolveModule(route);
      const builder = findModelBuilder(mod);
      if (!builder) return null;
      return builder(state);
    },
    dispatch(route, action, state) {
      const key = normalizeRoute(route);
      const mod = resolveModule(key);
      if (!mod) {
        return { ok: false, error: `Unknown route: ${route}` };
      }
      const dispatcher = findDispatcher(mod);
      if (!dispatcher) {
        return { ok: false, error: `No dispatcher for route: ${key}` };
      }
      return dispatcher(action, state);
    },
    sync(explicitRoute) {
      const key = normalizeRoute(explicitRoute) || normalizeRoute(getCurrentRawRoute());
      if (!key) return null;
      _lastRoute = key;
      if (GCCRoutes.has(key)) {
        try {
          _lastViewModel = GCCRoutes.getViewModel(key);
        } catch (_) {
          _lastViewModel = null;
        }
      } else {
        _lastViewModel = null;
      }
      return _lastViewModel ?? null;
    },
    get lastRoute() {
      return _lastRoute;
    },
    set lastRoute(val) {
      const norm = normalizeRoute(val);
      if (norm) _lastRoute = norm;
    },
    get lastViewModel() {
      return _lastViewModel;
    },
    set lastViewModel(val) {
      _lastViewModel = val ?? null;
    },
  };
  function tryWrap() {
    if (typeof window === 'undefined') return true;
    window.GCCRoutes = GCCRoutes;
    const g8 = window.GCC8;
    if (!g8 || typeof g8 !== 'object') return false;
    if (typeof g8.render === 'function' && !g8._routeBridgeRenderWrapped) {
      const origRender = g8.render;
      g8.render = function (...args) {
        const out = origRender.apply(this, args);
        try { GCCRoutes.sync(); } catch (_) {}
        return out;
      };
      g8._routeBridgeRenderWrapped = true;
    }
    if (typeof g8.dispatch === 'function' && !g8._routeBridgeDispatchWrapped) {
      const origDispatch = g8.dispatch;
      g8.dispatch = function (...args) {
        const out = origDispatch.apply(this, args);
        try { GCCRoutes.sync(); } catch (_) {}
        return out;
      };
      g8._routeBridgeDispatchWrapped = true;
    }
    const done = Boolean(g8._routeBridgeRenderWrapped && g8._routeBridgeDispatchWrapped);
    if (done) { try { GCCRoutes.sync(); } catch (_) {} }
    return done;
  }
  // GCC8 is assigned after DOMContentLoaded/load, so poll (capped) until it
  // exists, wrap exactly once, then stop. No engine hook exists or is needed.
  function installHooks() {
    if (tryWrap()) return;
    let ticks = 0;
    const timer = setInterval(() => {
      ticks += 1;
      if (tryWrap() || ticks >= 200) clearInterval(timer);
    }, 50);
  }
  installHooks();
})();
