(function () {
  const SQUAD_LIMIT = 15;
  const FOUNDATION_ROUNDS = 15;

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

  function toClubRef(c, userClubId) {
    const id = Number(c?.id ?? 0);
    return {
      id,
      name: String(c?.name ?? ''),
      shortName: String(c?.shortName ?? c?.abbr ?? ''),
      isUser: Boolean(c?.isUser || (userClubId != null && id === Number(userClubId))),
    };
  }

  function toPoolPlayer(p) {
    return {
      playerId: Number(p.id ?? p.playerId),
      name: String(p.name ?? ''),
      role: normalizeRole(p.role),
      ovr: Number(p.ovr ?? p.overall ?? 0),
      ...(p.age != null ? { age: Number(p.age) } : {}),
      ...(p.battingStyle ? { battingStyle: String(p.battingStyle) } : {}),
      ...(p.bowlingStyle ? { bowlingStyle: String(p.bowlingStyle) } : {}),
      ...(p.nationality ? { nationality: String(p.nationality) } : {}),
      ...(p.tag ? { tag: String(p.tag) } : {}),
    };
  }

  function resolveClubs(state) {
    const uid = state.userClubId ?? state.userClub?.id ?? 0;
    const rawClubs = Array.isArray(state.clubs) ? state.clubs : [];
    return rawClubs.map((c) => toClubRef(c, uid));
  }

  function resolveUserRoster(state) {
    if (Array.isArray(state.userRoster)) return state.userRoster;
    const uid = state.userClubId ?? state.userClub?.id;
    if (Array.isArray(state.clubs) && uid != null) {
      const club = state.clubs.find((c) => Number(c.id) === Number(uid));
      if (club && Array.isArray(club.roster)) return club.roster;
    }
    return [];
  }

  function resolveMode(state) {
    const d = state.draft || {};
    const off = state.offseason || {};
    if (d.mode === 'lottery' || d.stage === 'lottery' || off.phase === 'lottery') {
      return 'lottery';
    }
    if (d.mode === 'foundation' || d.isFoundation || Number(state.seasonNumber ?? 1) === 1 && !off.phase) {
      return 'foundation';
    }
    return 'annual';
  }

  function buildSnakeOrder(baseOrder, totalRounds, vacanciesByClub) {
    const cells = [];
    let overall = 1;
    const n = baseOrder.length;
    for (let round = 1; round <= totalRounds; round++) {
      const row = round % 2 === 1 ? baseOrder : [...baseOrder].reverse();
      for (let idx = 0; idx < n; idx++) {
        const club = row[idx];
        if (vacanciesByClub) {
          const needed = vacanciesByClub.get(club.id) ?? 0;
          if (round > needed) continue;
        }
        cells.push({
          overall,
          round,
          pickInRound: idx + 1,
          club,
        });
        overall++;
      }
    }
    return cells;
  }

  function buildDraftRoomViewModel(overrideState) {
    const state = getState(overrideState);
    const d = state.draft || {};
    const off = state.offseason || {};
    const mode = resolveMode(state);
    const clubs = resolveClubs(state);
    const userClub = clubs.find((c) => c.isUser) || clubs[0] || { id: 0, name: 'User Club', shortName: 'USR', isUser: true };

    const rawOrder = Array.isArray(d.order) && d.order.length > 0
      ? d.order.map((c) => toClubRef(typeof c === 'object' ? c : clubs.find((cl) => Number(cl.id) === Number(c)) || { id: c }, userClub.id))
      : Array.isArray(state.draftDrawData?.order) && state.draftDrawData.order.length > 0
        ? state.draftDrawData.order.map((c) => toClubRef(typeof c === 'object' ? c : clubs.find((cl) => Number(cl.id) === Number(c)) || { id: c }, userClub.id))
        : clubs;

    const isFoundation = mode === 'foundation' || Boolean(d.isFoundation);
    const vacanciesByClub = isFoundation ? null : new Map();
    if (!isFoundation) {
      rawOrder.forEach((c) => {
        const clubObj = (state.clubs || []).find((cl) => Number(cl.id) === c.id);
        const initialCount = Number(
          d.initialRosterCounts?.[c.id] ??
          (clubObj?.roster ? clubObj.roster.length - (d.picks || []).filter((pk) => Number(pk.clubId) === c.id).length : SQUAD_LIMIT - 2)
        );
        const vac = Math.max(0, SQUAD_LIMIT - Math.max(0, initialCount));
        vacanciesByClub.set(c.id, vac);
      });
    }

    const totalRounds = isFoundation
      ? FOUNDATION_ROUNDS
      : Math.max(1, Number(d.totalRounds ?? Math.max(0, ...Array.from(vacanciesByClub?.values() || [1]))));

    const schedule = buildSnakeOrder(rawOrder, totalRounds, vacanciesByClub);
    const picks = Array.isArray(d.picks) ? d.picks : [];
    const totalPicks = schedule.length;
    const isComplete = mode !== 'lottery' && (Boolean(d.complete) || (totalPicks > 0 && picks.length >= totalPicks));
    const currentIndex = isComplete ? totalPicks : Math.min(picks.length, Math.max(0, totalPicks - 1));
    const activeCell = !isComplete && mode !== 'lottery' ? schedule[currentIndex] || null : null;

    const board = schedule.map((slot, idx) => {
      const made = picks[idx];
      if (made) {
        return {
          ...slot,
          status: 'picked',
          player: toPoolPlayer(made.player || made),
        };
      }
      if (!isComplete && mode !== 'lottery' && idx === currentIndex) {
        return {
          ...slot,
          status: 'onTheClock',
        };
      }
      return {
        ...slot,
        status: 'upcoming',
      };
    });

    const lotteryOrder = rawOrder.map((club, idx) => {
      const meta = (state.draftDrawData?.entries || d.lotteryEntries || []).find(
        (e) => Number(e.clubId ?? e.id) === club.id
      ) || {};
      const allocatedRounds = schedule
        .filter((s) => s.club.id === club.id)
        .map((s) => ({ round: s.round, overall: s.overall }));
      return {
        pickOrder: idx + 1,
        club,
        ...(meta.previousStanding != null ? { previousStanding: Number(meta.previousStanding) } : {}),
        ...(meta.lotteryOddsPct != null ? { lotteryOddsPct: Number(meta.lotteryOddsPct) } : {}),
        allocatedRounds,
      };
    });

    const userRoster = resolveUserRoster(state).map(toPoolPlayer);
    const byRole = { BAT: 0, WK: 0, AR: 0, BOWL: 0 };
    userRoster.forEach((p) => {
      byRole[p.role] = (byRole[p.role] || 0) + 1;
    });
    const vacanciesRemaining = Math.max(0, SQUAD_LIMIT - userRoster.length);

    const allocatedPicks = board
      .filter((cell) => cell.club.id === userClub.id)
      .map((cell) => ({
        round: cell.round,
        overall: cell.overall,
        status: cell.status === 'picked' ? 'used' : cell.status === 'onTheClock' ? 'current' : 'upcoming',
        ...(cell.player ? { pickedPlayer: cell.player } : {}),
      }));

    const recentSelections = picks
      .map((pk, idx) => {
        const slot = schedule[idx];
        const club = slot?.club || toClubRef(clubs.find((c) => Number(c.id) === Number(pk.clubId)) || { id: pk.clubId }, userClub.id);
        return {
          overall: slot?.overall ?? idx + 1,
          round: slot?.round ?? Number(pk.round ?? 1),
          club,
          player: toPoolPlayer(pk.player || pk),
        };
      })
      .reverse();

    const pool = (Array.isArray(d.pool) ? d.pool : []).map(toPoolPlayer);
    const onTheClock = activeCell ? activeCell.club : null;
    const isSimulating = Boolean(d.isSimulating);
    const canUserPick = Boolean(
      mode !== 'lottery' &&
      !isComplete &&
      !isSimulating &&
      onTheClock &&
      onTheClock.id === userClub.id &&
      vacanciesRemaining > 0
    );

    const completionRoute = isComplete ? (isFoundation ? '@05' : '@10') : null;

    const actions = [{ type: 'TOGGLE_DRAFT_BOARD' }];
    pool.forEach((p) => {
      actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId: p.playerId });
    });

    if (mode === 'lottery') {
      actions.push({ type: 'START_DRAFT' });
    } else if (!isComplete) {
      if (canUserPick) {
        pool.forEach((p) => {
          actions.push({ type: 'DRAFT_PLAYER', playerId: p.playerId });
        });
      } else if (!isSimulating) {
        actions.push({ type: 'SIM_NEXT_PICK' });
        if (vacanciesRemaining > 0) {
          actions.push({ type: 'SIM_TO_USER_PICK' });
        }
      }
      if (!isSimulating) {
        actions.push({ type: 'AUTO_PICK_REMAINING' });
      }
    } else if (completionRoute === '@05') {
      actions.push({ type: 'ENTER_TEAM_ROOM' });
    } else if (completionRoute === '@10') {
      actions.push({ type: 'RETURN_TO_OFFSEASON' });
    }

    return {
      year: Number(state.year ?? 2008),
      mode,
      isComplete,
      completionRoute,
      currentRound: activeCell ? activeCell.round : totalRounds,
      totalRounds,
      currentOverallPick: activeCell ? activeCell.overall : totalPicks,
      totalPicks,
      onTheClock,
      canUserPick,
      isSimulating,
      boardOpen: Boolean(d.boardOpen),
      lotteryOrder,
      pool,
      board,
      recentSelections,
      squad: {
        totalPicked: userRoster.length,
        squadLimit: SQUAD_LIMIT,
        vacanciesRemaining,
        byRole,
        roster: userRoster,
      },
      allocatedPicks,
      actions,
    };
  }

  function dispatchDraftRoomAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid draft action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildDraftRoomViewModel(state);

    const allowed = vm.actions.some(
      (a) => a.type === action.type && (a.playerId == null || a.playerId === action.playerId)
    );
    if (!allowed) {
      throw new Error(`Illegal draft action ${action.type} in mode ${vm.mode}`);
    }

    if (typeof engineOverride?.applyDraftAction === 'function') {
      engineOverride.applyDraftAction(action);
      return { ok: true };
    }

    state.draft = state.draft || {};
    switch (action.type) {
      case 'TOGGLE_DRAFT_BOARD':
        state.draft.boardOpen = !state.draft.boardOpen;
        break;
      case 'OPEN_PLAYER_DOSSIER':
        if (X?.dispatch) X.dispatch('player', [action.playerId]);
        break;
      case 'START_DRAFT':
        state.draft.stage = 'draft';
        state.draft.mode = state.draft.isFoundation ? 'foundation' : 'annual';
        if (state.offseason) state.offseason.phase = 'draft';
        if (typeof G?.startDraftFromLottery === 'function') G.startDraftFromLottery();
        else if (X?.dispatch) X.dispatch('startDraft');
        break;
      case 'DRAFT_PLAYER':
        if (typeof G?.draftPlayer === 'function') G.draftPlayer(action.playerId);
        else if (X?.dispatch) X.dispatch('draftPick', [action.playerId]);
        break;
      case 'SIM_NEXT_PICK':
        if (typeof G?.simNextDraftPick === 'function') G.simNextDraftPick();
        else if (X?.dispatch) X.dispatch('simDraftPick');
        break;
      case 'SIM_TO_USER_PICK':
        if (typeof G?.simToUserDraftPick === 'function') G.simToUserDraftPick();
        else if (X?.dispatch) X.dispatch('simToUserPick');
        break;
      case 'AUTO_PICK_REMAINING':
        if (typeof G?.autoPickRemainingDraft === 'function') G.autoPickRemainingDraft();
        else if (X?.dispatch) X.dispatch('autoDraft');
        break;
      case 'ENTER_TEAM_ROOM':
        if (X?.dispatch) X.dispatch('team');
        break;
      case 'RETURN_TO_OFFSEASON':
        state.offseason = state.offseason || {};
        state.offseason.phase = 'cuts';
        if (typeof G?.completeAnnualDraft === 'function') G.completeAnnualDraft();
        else if (X?.dispatch) X.dispatch('offseason');
        break;
      default:
        return { ok: false, error: `Unhandled draft action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCDraft = {
      buildDraftRoomViewModel,
      dispatchDraftRoomAction,
      model: buildDraftRoomViewModel,
      dispatch: dispatchDraftRoomAction,
    };
  }
})();
