(function(){
  const STEP_DEFS = [
    { id: 'market', label: 'Market & Retention' },
    { id: 'lottery', label: 'Draft Lottery', routesTo: '@04' },
    { id: 'draft', label: 'Annual Draft', routesTo: '@04' },
    { id: 'cuts', label: 'Final Cuts' },
    { id: 'ready', label: 'Squad Ready' },
  ];

  const SQUAD_LIMIT = 15;
  const MAX_VOLUNTARY_DEPARTURES = 4;
  const MAX_VOLUNTARY_CUTS = 2;

  function unavailable(reason) {
    return { status: 'unavailable', reason };
  }

  function toPlayerRef(p) {
    return {
      playerId: Number(p.id ?? p.playerId),
      name: String(p.name ?? ''),
      role: String(p.role ?? 'BAT'),
      ovr: Number(p.ovr ?? p.overall ?? 0),
      ...(p.age != null ? { age: Number(p.age) } : {}),
      ...(p.teamId != null ? { teamId: Number(p.teamId) } : {}),
    };
  }

  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  function normalizePhase(state) {
    const off = state.offseason || {};
    const rawPhase = off.phase;
    if (rawPhase === 'lottery' || rawPhase === 'draft' || rawPhase === 'cuts' || rawPhase === 'ready') {
      return rawPhase;
    }
    if (state.draft?.active || state.draft?.stage === 'draft') return 'draft';
    if (state.draft?.stage === 'lottery' || state.draftDrawData) return 'lottery';
    return 'market';
  }

  function buildSteps(phase) {
    const activeIdx = STEP_DEFS.findIndex((s) => s.id === phase);
    return STEP_DEFS.map((step, idx) => ({
      id: step.id,
      label: step.label,
      state: idx < activeIdx ? 'done' : idx === activeIdx ? 'current' : 'upcoming',
      ...(step.routesTo ? { routesTo: step.routesTo } : {}),
    }));
  }

  function resolveUserClub(state) {
    if (Array.isArray(state.clubs)) {
      return state.clubs.find((c) => c.id === state.userClubId || c.isUser) || state.clubs[0] || null;
    }
    return state.userClub || null;
  }

  function resolveRoster(state) {
    if (Array.isArray(state.userRoster)) return state.userRoster;
    const club = resolveUserClub(state);
    if (club && Array.isArray(club.roster)) return club.roster;
    if (Array.isArray(state.players)) {
      const uid = club?.id ?? state.userClubId;
      return uid != null ? state.players.filter((p) => p.clubId === uid || p.teamId === uid) : [];
    }
    return [];
  }

  function resolveLastSeason(state) {
    const snap = state.offseasonSnapshot || state.lastSeasonSnapshot || null;
    const history = Array.isArray(state.dynasty?.history)
      ? state.dynasty.history
      : Array.isArray(state.careerArchive)
        ? state.careerArchive
        : [];
    const prevEntry = history.find((entry) => Number(entry.year) === Number(state.year) - 1) || history[history.length - 1] || null;
    const reason = state.isLegacySave ? 'legacy-save' : 'post-reset';

    const championSource = snap?.champion || prevEntry?.champion || null;
    const champion = championSource && (championSource.id != null || championSource.abbr)
      ? {
          id: Number(championSource.id ?? 0),
          name: String(championSource.name ?? ''),
          shortName: String(championSource.shortName ?? championSource.abbr ?? ''),
        }
      : unavailable(reason);

    const posSource = snap?.userFinishingPosition ?? prevEntry?.userFinishingPosition ?? prevEntry?.userPos;
    const userFinishingPosition = typeof posSource === 'number' && posSource > 0
      ? posSource
      : unavailable(reason);

    const performersSource = snap?.topPerformers ?? prevEntry?.topPerformers;
    const topPerformers = Array.isArray(performersSource) && performersSource.length > 0
      ? performersSource.map((p) => ({
          playerId: Number(p.playerId ?? p.id ?? 0),
          name: String(p.name ?? ''),
          stat: String(p.stat ?? ''),
          ...(p.role ? { role: String(p.role) } : {}),
        }))
      : unavailable(reason);

    const momentsSource = snap?.keyMoments ?? prevEntry?.keyMoments;
    const keyMoments = Array.isArray(momentsSource) && momentsSource.length > 0
      ? momentsSource.map(String)
      : unavailable(reason);

    const strengthsSource = snap?.strengths ?? prevEntry?.strengths;
    const strengths = Array.isArray(strengthsSource) && strengthsSource.length > 0
      ? strengthsSource.map(String)
      : unavailable(reason);

    return {
      champion,
      userFinishingPosition,
      topPerformers,
      keyMoments,
      strengths,
    };
  }

  function resolveScoutingBrief(state) {
    const scout = state.offseasonScouting || state.scoutingReport || null;
    const reason = state.isLegacySave ? 'legacy-save' : 'post-reset';
    if (!scout || (!scout.powerplay && !scout.middle && !scout.death)) {
      return unavailable(reason);
    }
    return {
      powerplay: String(scout.powerplay ?? ''),
      middle: String(scout.middle ?? ''),
      death: String(scout.death ?? ''),
      recommendations: Array.isArray(scout.recommendations) ? scout.recommendations.map(String) : [],
    };
  }

  function resolveDevelopment(state) {
    const raw = Array.isArray(state.offseasonDevelopment) ? state.offseasonDevelopment : [];
    return raw.map((item) => {
      const ovrBefore = Number(item.ovrBefore ?? item.prevOvr ?? item.ovr ?? 0);
      const ovrAfter = Number(item.ovrAfter ?? item.newOvr ?? item.ovr ?? 0);
      return {
        playerId: Number(item.playerId ?? item.id ?? 0),
        name: String(item.name ?? ''),
        ovrBefore,
        ovrAfter,
        ovrDelta: Number(item.ovrDelta ?? ovrAfter - ovrBefore),
        recordedChanges: Array.isArray(item.recordedChanges) ? item.recordedChanges.map(String) : [],
      };
    });
  }

  function buildActions(phase, rosterCount, vacancies, budget, pendingConfirm) {
    const actions = [{ type: 'OPEN_ARCHIVE' }];

    if (phase === 'market') {
      if (budget.tradesRemaining > 0) {
        actions.push({ type: 'OPEN_TRADE_DESK' });
      }
      if (rosterCount === SQUAD_LIMIT && vacancies === 0) {
        actions.push({ type: 'KEEP_SQUAD' });
      }
      if (vacancies > 0) {
        actions.push({ type: 'REQUEST_DRAFT_DRAW' });
        if (pendingConfirm === 'DRAFT_DRAW') {
          actions.push({ type: 'START_DRAFT_DRAW' });
        }
      }
    } else if (phase === 'lottery') {
      actions.push({ type: 'START_DRAFT_DRAW' });
    } else if (phase === 'draft') {
      actions.push({ type: 'START_ANNUAL_DRAFT' });
    } else if (phase === 'cuts') {
      if (!budget.isOverfull && rosterCount <= SQUAD_LIMIT) {
        actions.push({ type: 'LODGE_FINAL_LIST' });
      }
    } else if (phase === 'ready') {
      actions.push({ type: 'ENTER_TEAM_ROOM' });
    }

    return actions;
  }

  function buildOffseasonViewModel(overrideState) {
    const state = getState(overrideState);
    const off = state.offseason || {};
    const phase = normalizePhase(state);
    const roster = resolveRoster(state);
    const rosterCount = roster.length;
    const vacancies = Math.max(0, SQUAD_LIMIT - rosterCount);
    const overfullBy = Math.max(0, rosterCount - SQUAD_LIMIT);

    const retired = Array.isArray(off.retired) ? off.retired.map(toPlayerRef) : [];
    const released = Array.isArray(off.released) ? off.released.map(toPlayerRef) : [];
    const tradedOut = Array.isArray(off.tradedOut) ? off.tradedOut.map(toPlayerRef) : [];
    const incoming = Array.isArray(off.incoming) ? off.incoming.map(toPlayerRef) : [];

    const cutsUsed = Number(off.cutsUsed ?? released.length);
    const cutsLimit = Number(off.cutsLimit ?? MAX_VOLUNTARY_CUTS);
    const voluntaryUsed = Number(off.voluntaryDeparturesUsed ?? (released.length + tradedOut.length));
    const voluntaryDeparturesRemaining = Math.max(0, MAX_VOLUNTARY_DEPARTURES - voluntaryUsed);
    const tradesRemaining = Math.max(0, Number(off.tradesRemaining ?? (MAX_VOLUNTARY_DEPARTURES - voluntaryUsed)));

    const budget = {
      retiredCount: retired.length,
      cutsUsed,
      cutsLimit,
      voluntaryDeparturesRemaining,
      tradesRemaining,
      isOverfull: overfullBy > 0,
    };

    const pendingConfirm = off.pendingConfirm || null;
    const actions = buildActions(phase, rosterCount, vacancies, budget, pendingConfirm);

    const managedRoster = roster.map((p) => {
      const pid = Number(p.id ?? p.playerId);
      const isReplacement = Boolean(p.isReplacement || p.injuryCoverFor);
      let releaseDisabled = false;
      let releaseDisabledReason;

      if (isReplacement) {
        releaseDisabled = true;
        releaseDisabledReason = 'Injury-cover replacement cannot be released in market';
      } else if (phase === 'market' && (cutsUsed >= cutsLimit || voluntaryDeparturesRemaining <= 0)) {
        releaseDisabled = true;
        releaseDisabledReason = 'Offseason departure or cut limit reached';
      } else if (phase !== 'market' && phase !== 'cuts') {
        releaseDisabled = true;
        releaseDisabledReason = 'Roster changes locked during draft';
      }

      actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId: pid });

      if (phase === 'market' && !releaseDisabled) {
        actions.push({ type: 'REQUEST_RELEASE', playerId: pid });
        if (pendingConfirm === `RELEASE_${pid}`) {
          actions.push({ type: 'CONFIRM_RELEASE', playerId: pid });
        }
      }
      if (phase === 'cuts' && overfullBy > 0) {
        actions.push({ type: 'REQUEST_FINAL_CUT', playerId: pid });
        if (pendingConfirm === `FINAL_CUT_${pid}`) {
          actions.push({ type: 'CONFIRM_FINAL_CUT', playerId: pid });
        }
      }

      return {
        ...toPlayerRef(p),
        ...(p.contractYears != null ? { contractYears: Number(p.contractYears) } : {}),
        ...(p.form ? { form: String(p.form) } : {}),
        ...(p.injured != null ? { injured: Boolean(p.injured) } : {}),
        releaseDisabled,
        ...(releaseDisabledReason ? { releaseDisabledReason } : {}),
        isReplacement,
      };
    });

    const pickGuide = phase === 'market' && !off.drawCompleted
      ? null
      : {
          allocatedPicks: Array.isArray(off.allocatedPicks)
            ? off.allocatedPicks.map((pk) => ({
                round: Number(pk.round),
                overall: Number(pk.overall),
              }))
            : [],
          supplementaryNote: off.supplementaryNote ? String(off.supplementaryNote) : null,
        };

    const saveStatus = state.saveError
      ? {
          state: 'error',
          message: String(state.saveError.message || 'Failed to save offseason progress'),
          ...(state.saveError.code ? { code: String(state.saveError.code) } : {}),
        }
      : null;

    return {
      year: Number(state.year ?? 2008),
      phase,
      steps: buildSteps(phase),
      vacancies,
      budget,
      lastSeason: resolveLastSeason(state),
      movements: { retired, released, tradedOut, incoming },
      arrivals: Array.isArray(off.arrivals) ? off.arrivals.map(toPlayerRef) : [],
      development: resolveDevelopment(state),
      scoutingBrief: resolveScoutingBrief(state),
      managedRoster,
      finalRoster: {
        locked: phase === 'ready' || (phase === 'cuts' && overfullBy === 0 && rosterCount === SQUAD_LIMIT),
        players: roster.map(toPlayerRef),
        overfullBy,
      },
      pickGuide,
      saveStatus,
      actions,
    };
  }

  function dispatchOffseasonAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid offseason action.' };
    }
    if (action.type === 'ADVANCE_SEASON') {
      throw new Error('ADVANCE_SEASON is explicitly rejected in Unified 10.6');
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildOffseasonViewModel(state);

    const allowed = vm.actions.some(
      (a) => a.type === action.type && (a.playerId == null || a.playerId === action.playerId)
    );
    if (!allowed) {
      throw new Error(`Illegal offseason action ${action.type} in phase ${vm.phase}`);
    }

    if (typeof engineOverride?.applyOffseasonAction === 'function') {
      engineOverride.applyOffseasonAction(action);
      return { ok: true };
    }

    state.offseason = state.offseason || {};
    switch (action.type) {
      case 'OPEN_ARCHIVE':
        if (X?.dispatch) X.dispatch('archive');
        break;
      case 'OPEN_TRADE_DESK':
        if (X?.dispatch) X.dispatch('trade');
        break;
      case 'OPEN_PLAYER_DOSSIER':
        if (X?.dispatch) X.dispatch('player', [action.playerId]);
        break;
      case 'REQUEST_RELEASE':
        state.offseason.pendingConfirm = `RELEASE_${action.playerId}`;
        break;
      case 'CONFIRM_RELEASE':
        state.offseason.pendingConfirm = null;
        if (typeof G?.releasePlayer === 'function') G.releasePlayer(action.playerId);
        else if (X?.dispatch) X.dispatch('releasePlayer', [action.playerId]);
        break;
      case 'KEEP_SQUAD':
        state.offseason.phase = 'ready';
        if (typeof G?.keepOffseasonSquad === 'function') G.keepOffseasonSquad();
        break;
      case 'REQUEST_DRAFT_DRAW':
        state.offseason.pendingConfirm = 'DRAFT_DRAW';
        break;
      case 'START_DRAFT_DRAW':
        state.offseason.pendingConfirm = null;
        state.offseason.phase = 'lottery';
        if (typeof G?.startDraftLottery === 'function') G.startDraftLottery();
        else if (X?.dispatch) X.dispatch('draftLottery');
        break;
      case 'START_ANNUAL_DRAFT':
        state.offseason.phase = 'draft';
        if (typeof G?.startAnnualDraft === 'function') G.startAnnualDraft();
        else if (X?.dispatch) X.dispatch('draft');
        break;
      case 'REQUEST_FINAL_CUT':
        state.offseason.pendingConfirm = `FINAL_CUT_${action.playerId}`;
        break;
      case 'CONFIRM_FINAL_CUT':
        state.offseason.pendingConfirm = null;
        if (typeof G?.cutOffseasonPlayer === 'function') G.cutOffseasonPlayer(action.playerId);
        else if (X?.dispatch) X.dispatch('cutPlayer', [action.playerId]);
        break;
      case 'LODGE_FINAL_LIST':
        state.offseason.phase = 'ready';
        if (typeof G?.lodgeFinalList === 'function') G.lodgeFinalList();
        break;
      case 'ENTER_TEAM_ROOM':
        if (typeof G?.beginNewSeason === 'function') G.beginNewSeason();
        else if (X?.dispatch) X.dispatch('team');
        break;
      default:
        return { ok: false, error: `Unhandled offseason action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCOffseason = {
      buildOffseasonViewModel,
      dispatchOffseasonAction,
      model: buildOffseasonViewModel,
      dispatch: dispatchOffseasonAction,
    };
  }
})();
