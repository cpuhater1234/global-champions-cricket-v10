(function () {
  const ROUTE_MAP = {
    home: 'title',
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
    if (!raw || typeof raw !== 'string') return null;
    const trimmed = raw.trim();
    return ROUTE_MAP[trimmed] || trimmed;
  }
  function resolveModule(route) {
    const key = normalizeRoute(route);
    const getter = key ? ROUTES[key] : null;
    return typeof getter === 'function' ? getter() : null;
  }
  function getCurrentRawRoute() {
    if (typeof window === 'undefined') return null;
    return (
      window.GCC8?.ui?.view ||
      window.GCC?.state?.activeTab ||
      window.localStorage?.getItem('gcc-active-tab') ||
      null
    );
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
      const key = normalizeRoute(explicitRoute || getCurrentRawRoute());
      if (!key) return null;
      GCCRoutes.lastRoute = key;
      if (GCCRoutes.has(key)) {
        try {
          GCCRoutes.lastViewModel = GCCRoutes.getViewModel(key);
        } catch (_) {
          GCCRoutes.lastViewModel = null;
        }
      } else {
        GCCRoutes.lastViewModel = null;
      }
      return GCCRoutes.lastViewModel ?? null;
    },
    lastRoute: null,
    lastViewModel: null,
  };
  function installHooks() {
    if (typeof window === 'undefined') return;
    window.GCCRoutes = GCCRoutes;
    const g8 = window.GCC8;
    if (g8 && typeof g8 === 'object') {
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
    }
    try { GCCRoutes.sync(); } catch (_) {}
  }
  installHooks();
  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', installHooks, { once: true });
    }
    window.addEventListener('load', installHooks, { once: true });
  }
})();