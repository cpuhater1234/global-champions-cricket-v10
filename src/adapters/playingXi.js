(function () {
  const XI_LIMIT = 11;
  const KEEPER_MIN_RATING = 65;
  const MIN_BOWLING_OPTIONS = 5;

  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  function normalizeRole(raw) {
    const r = String(raw || 'BAT').toUpperCase();
    if (r === 'WK' || r === 'KEEPER') return 'WK';
    if (r === 'AR' || r === 'ALL' || r === 'ALLROUNDER') return 'AR';
    if (r === 'BOWL' || r === 'BWL' || r === 'BOWLER') return 'BOWL';
    return 'BAT';
  }

  function resolveUserClub(state) {
    const uid = state.userClubId ?? state.userClub?.id;
    if (Array.isArray(state.clubs) && uid != null) {
      return state.clubs.find((c) => Number(c.id) === Number(uid)) || state.clubs[0] || null;
    }
    return state.userClub || null;
  }

  function resolveRoster(state) {
    const club = resolveUserClub(state);
    const abbr = club?.abbr ?? state.userClub?.abbr;
    const teamIds = abbr && state.teams ? state.teams[abbr] : null;
    if (Array.isArray(teamIds)) {
      const byId = new Map();
      const pool = state.players || state.playerMap || state.allPlayers || [];
      if (Array.isArray(pool)) {
        for (const p of pool) byId.set(String(p.id ?? p.playerId), p);
      } else if (pool && typeof pool === 'object') {
        for (const [k, p] of Object.entries(pool)) byId.set(String(k), p);
      }
      return teamIds.map((id) => (typeof id === 'object' ? id : byId.get(String(id)) || { id })).filter(Boolean);
    }
    if (Array.isArray(state.userRoster)) return state.userRoster;
    if (club && Array.isArray(club.roster)) return club.roster;
    return [];
  }
  function resolveSelectedIds(state, roster) {
    const raw = state.battingOrder ?? state.xi ?? state.playingXIIds ?? state.xiIds ?? state.teamRoom?.xiIds;
    if (Array.isArray(raw) && raw.length > 0) return raw.map(Number);
    const marked = roster.filter((p) => p.inXI || p.selected);
    return marked.map((p) => Number(p.id ?? p.playerId));
  }

  function isPlayerOut(p) {
    return Boolean(p.injuryStatus === 'OUT' || p.injuredOut || p.outInjured || (p.injured && p.injurySeverity !== 'minor'));
  }

  function toPlayerRow(p, opts = {}) {
    const playerId = Number(p.id ?? p.playerId);
    const injured = isPlayerOut(p);
    return {
      playerId,
      name: String(p.name ?? ''),
      role: normalizeRole(p.role),
      ovr: Number(p.ovr ?? p.overall ?? 0),
      ...(p.battingScore != null || p.batting != null ? { battingScore: Number(p.battingScore ?? p.batting) } : {}),
      ...(p.bowlingScore != null || p.bowling != null ? { bowlingScore: Number(p.bowlingScore ?? p.bowling) } : {}),
      ...(p.keeping != null ? { keeping: Number(p.keeping) } : {}),
      injured,
      injuryStatus: injured ? 'OUT' : 'FIT',
      ...(p.injuryLabel ? { injuryLabel: String(p.injuryLabel) } : {}),
      ...(opts.battingOrder != null ? { battingOrder: opts.battingOrder } : {}),
      canPick: Boolean(opts.canPick),
      canSwap: Boolean(opts.canSwap),
      isPendingSwapIn: Boolean(opts.isPendingSwapIn),
      isSwapOutTarget: Boolean(opts.isSwapOutTarget),
    };
  }

  function resolveContext(state, xiRaw) {
    const hasOutInXI = xiRaw.some(isPlayerOut);
    if (state.teamRoom?.context === 'injury-replacement' || (hasOutInXI && state.schedule?.length > 0)) {
      return 'injury-replacement';
    }
    if (state.teamRoom?.context === 'mid-season' || (Array.isArray(state.schedule) && state.schedule.length > 0)) {
      return 'mid-season';
    }
    return 'pre-season';
  }

  function resolveReturnRoute(state, context) {
    if (state.teamReturn === '@09' || state.teamReturn === 'finals') return '@09';
    if (context === 'injury-replacement' && state.finals?.stage) return '@09';
    return '@06';
  }

  function buildNextFixture(state) {
    const f = state.nextFixture || (Array.isArray(state.schedule) ? state.schedule.find((fx) => !fx.played) : null);
    if (!f) return null;
    return {
      round: Number(f.round ?? 1),
      homeAway: f.homeAway === 'AWAY' || f.isAway ? 'AWAY' : 'HOME',
      opponentName: String(f.opponentName ?? f.opponent?.name ?? ''),
      opponentShortName: String(f.opponentShortName ?? f.opponent?.shortName ?? f.opponent?.abbr ?? ''),
      ground: String(f.ground ?? f.venue ?? ''),
      pitchTrait: String(f.pitchTrait ?? f.pitch ?? 'Balanced'),
      weather: String(f.weather ?? 'Clear'),
      ...(f.groundReport ? { groundReport: String(f.groundReport) } : {}),
    };
  }

  function buildPlayingXIViewModel(overrideState) {
    const state = getState(overrideState);
    const roster = resolveRoster(state);
    const byId = new Map(roster.map((p) => [Number(p.id ?? p.playerId), p]));
    const selectedIds = resolveSelectedIds(state, roster).filter((id) => byId.has(id));
    const selectedSet = new Set(selectedIds);
    const xiRaw = selectedIds.map((id) => byId.get(id));
    const benchRaw = roster.filter((p) => !selectedSet.has(Number(p.id ?? p.playerId)));

    const context = resolveContext(state, xiRaw);
    const returnRoute = resolveReturnRoute(state, context);
    const pendingSwapInId = state.teamRoom?.pendingSwapInId != null ? Number(state.teamRoom.pendingSwapInId) : null;
    const validPendingIn = pendingSwapInId != null && !selectedSet.has(pendingSwapInId) && byId.has(pendingSwapInId)
      ? byId.get(pendingSwapInId)
      : null;

    const selectedCount = xiRaw.length;
    const injuredOutInXI = xiRaw.filter(isPlayerOut).length;
    const xi = xiRaw.map((p, idx) =>
      toPlayerRow(p, {
        battingOrder: idx + 1,
        canPick: false,
        canSwap: false,
        isPendingSwapIn: false,
        isSwapOutTarget: Boolean(validPendingIn),
      })
    );

    const bench = benchRaw.map((p) => {
      const pid = Number(p.id ?? p.playerId);
      const out = isPlayerOut(p);
      return toPlayerRow(p, {
        canPick: !out && selectedCount < XI_LIMIT && !validPendingIn,
        canSwap: !out && selectedCount >= XI_LIMIT && !validPendingIn,
        isPendingSwapIn: Boolean(validPendingIn && Number(validPendingIn.id ?? validPendingIn.playerId) === pid),
        isSwapOutTarget: false,
      });
    });

    const pendingSwapIn = validPendingIn
      ? toPlayerRow(validPendingIn, { isPendingSwapIn: true })
      : null;

    const recognisedKeeper = xiRaw.some((p) => Number(p.keeping ?? 0) >= KEEPER_MIN_RATING || normalizeRole(p.role) === 'WK');
    const bowlingOptions = xiRaw.filter((p) => {
      const r = normalizeRole(p.role);
      return r === 'BOWL' || r === 'AR' || Number(p.bowlingScore ?? p.bowling ?? 0) >= 60;
    }).length;

    const advisoryWarnings = [];
    if (selectedCount > 0 && !recognisedKeeper) {
      advisoryWarnings.push('No recognised wicketkeeper (keeping >= 65) in XI.');
    }
    if (selectedCount > 0 && bowlingOptions < MIN_BOWLING_OPTIONS) {
      advisoryWarnings.push(`Only ${bowlingOptions} bowling options selected (5 recommended).`);
    }

    const avg = (arr) => (arr.length ? Math.round(arr.reduce((a, b) => a + b, 0) / arr.length) : 0);
    const xiRating = avg(xiRaw.map((p) => Number(p.ovr ?? p.overall ?? 0)));
    const battingScore = avg(xiRaw.map((p) => Number(p.battingScore ?? p.batting ?? p.ovr ?? 0)));
    const bowlingScore = avg(xiRaw.map((p) => Number(p.bowlingScore ?? p.bowling ?? p.ovr ?? 0)));
    const oversCapacity = Math.min(20, bowlingOptions * 4);
    const nextFixture = buildNextFixture(state);

    const blockingReasons = [];
    if (selectedCount < XI_LIMIT) {
      blockingReasons.push(`Select ${XI_LIMIT - selectedCount} More`);
    } else if (selectedCount > XI_LIMIT) {
      blockingReasons.push(`Remove ${selectedCount - XI_LIMIT} Player${selectedCount - XI_LIMIT === 1 ? '' : 's'}`);
    }
    if (injuredOutInXI > 0) {
      blockingReasons.push(`${injuredOutInXI} injured OUT player${injuredOutInXI === 1 ? '' : 's'} must be replaced.`);
    }

    const canConfirm = selectedCount === XI_LIMIT && injuredOutInXI === 0;
    let confirmLabel = 'Confirm XI';
    if (selectedCount < XI_LIMIT) {
      confirmLabel = `Select ${XI_LIMIT - selectedCount} More`;
    } else if (injuredOutInXI > 0) {
      confirmLabel = 'Replace Injured OUT Player';
    } else if (context === 'pre-season') {
      confirmLabel = 'Lodge XI & Start Season';
    } else if (context === 'injury-replacement') {
      confirmLabel = 'Confirm Injury Replacement';
    }

    const actions = [
      { type: 'OPEN_TEAM_ANALYSIS' },
      { type: 'SELECT_RECOMMENDED_XI' },
      { type: 'RESET_NATURAL_ORDER' },
      { type: 'CLEAR_XI' },
    ];

    roster.forEach((p) => {
      actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId: Number(p.id ?? p.playerId) });
    });

    if (validPendingIn) {
      actions.push({ type: 'CANCEL_SWAP' });
      const inId = Number(validPendingIn.id ?? validPendingIn.playerId);
      xi.forEach((row) => {
        actions.push({ type: 'REPLACE_XI', outPlayerId: row.playerId, inPlayerId: inId });
      });
    } else {
      bench.forEach((row) => {
        if (row.canPick) actions.push({ type: 'ADD_TO_XI', playerId: row.playerId });
        if (row.canSwap) actions.push({ type: 'BEGIN_SWAP', playerId: row.playerId });
      });
      xi.forEach((row, idx) => {
        actions.push({ type: 'REMOVE_FROM_XI', playerId: row.playerId });
        if (idx > 0) actions.push({ type: 'MOVE_BATTING_SLOT', playerId: row.playerId, direction: 'up' });
        if (idx < xi.length - 1) actions.push({ type: 'MOVE_BATTING_SLOT', playerId: row.playerId, direction: 'down' });
      });
    }

    if (canConfirm) {
      actions.push({ type: 'CONFIRM_PLAYING_XI' });
    }

    return {
      year: Number(state.year ?? 2008),
      context,
      returnRoute,
      nextFixture,
      xi,
      bench,
      pendingSwapIn,
      pitchRail: {
        xiRating,
        battingScore,
        bowlingScore,
        oversCapacity,
        groundReport: nextFixture?.groundReport ?? null,
        recognisedKeeper,
        bowlingOptions,
        advisoryWarnings,
      },
      eligibility: {
        selectedCount,
        injuredOutInXI,
        canConfirm,
        confirmLabel,
        blockingReasons,
      },
      actions,
    };
  }

  function dispatchPlayingXIAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Playing XI action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildPlayingXIViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'REPLACE_XI') {
        return a.outPlayerId === action.outPlayerId && a.inPlayerId === action.inPlayerId;
      }
      if (action.type === 'MOVE_BATTING_SLOT') {
        return a.playerId === action.playerId && a.direction === action.direction;
      }
      return a.playerId == null || a.playerId === action.playerId;
    });

    if (!allowed) {
      throw new Error(`Illegal Playing XI action ${action.type} in context ${vm.context}`);
    }

    if (typeof engineOverride?.applyPlayingXIAction === 'function') {
      engineOverride.applyPlayingXIAction(action);
      return { ok: true };
    }

    state.teamRoom = state.teamRoom || {};
    const syncXI = (ids) => {
      state.xi = [...ids];
      state.battingOrder = [...ids];
      state.playingXIIds = [...ids];
    };
    const currentIds = Array.isArray(state.battingOrder) && state.battingOrder.length
      ? [...state.battingOrder]
      : Array.isArray(state.xi) && state.xi.length
        ? [...state.xi]
        : Array.isArray(state.playingXIIds)
          ? [...state.playingXIIds]
          : vm.xi.map((r) => r.playerId);
    switch (action.type) {
      case 'OPEN_TEAM_ANALYSIS':
        if (X?.dispatch) X.dispatch('teamAnalysis');
        break;
      case 'OPEN_PLAYER_DOSSIER':
        if (X?.dispatch) X.dispatch('player', [action.playerId]);
        break;
      case 'SELECT_RECOMMENDED_XI':
        if (typeof G?.autoXI === 'function') G.autoXI();
        else if (typeof G?.selectRecommendedXI === 'function') G.selectRecommendedXI();
        break;
      case 'RESET_NATURAL_ORDER':
        if (typeof G?.autoOrderXI === 'function') G.autoOrderXI();
        break;
      case 'CLEAR_XI':
        syncXI([]);
        state.teamRoom.pendingSwapInId = null;
        break;
      case 'ADD_TO_XI':
        if (!currentIds.includes(action.playerId)) currentIds.push(action.playerId);
        syncXI(currentIds);
        break;
      case 'REMOVE_FROM_XI':
        syncXI(currentIds.filter((id) => id !== action.playerId));
        break;
      case 'BEGIN_SWAP':
        state.teamRoom.pendingSwapInId = action.playerId;
        break;
      case 'CANCEL_SWAP':
        state.teamRoom.pendingSwapInId = null;
        break;
      case 'REPLACE_XI': {
        const idx = currentIds.indexOf(action.outPlayerId);
        if (idx >= 0) currentIds[idx] = action.inPlayerId;
        syncXI(currentIds);
        state.teamRoom.pendingSwapInId = null;
        break;
      }
      case 'MOVE_BATTING_SLOT': {
        const idx = currentIds.indexOf(action.playerId);
        const swapWith = action.direction === 'up' ? idx - 1 : idx + 1;
        if (idx >= 0 && swapWith >= 0 && swapWith < currentIds.length) {
          [currentIds[idx], currentIds[swapWith]] = [currentIds[swapWith], currentIds[idx]];
          syncXI(currentIds);
        }
        break;
      }
      case 'CONFIRM_PLAYING_XI':
        state.teamRoom.pendingSwapInId = null;
        if (typeof G?.confirmPlayingXI === 'function') G.confirmPlayingXI();
        else if (X?.dispatch) X.dispatch(vm.returnRoute === '@09' ? 'finals' : 'season');
        break;
      default:
        return { ok: false, error: `Unhandled Playing XI action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCPlayingXI = {
      buildPlayingXIViewModel,
      dispatchPlayingXIAction,
      model: buildPlayingXIViewModel,
      dispatch: dispatchPlayingXIAction,
    };
  }
})();
