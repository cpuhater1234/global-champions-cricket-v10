(function () {
  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  function toClubRef(c, userClubId) {
    if (!c) return null;
    const id = Number(c.id ?? 0);
    return {
      id,
      name: String(c.name ?? ''),
      shortName: String(c.shortName ?? c.abbr ?? ''),
      isUser: Boolean(c.isUser || (userClubId != null && id === Number(userClubId))),
    };
  }

  function formatAwardFigures(raw) {
    if (Array.isArray(raw.statStrip) && raw.statStrip.length > 0) {
      return raw.statStrip.slice(0, 3).map((s) => ({
        label: String(s.label ?? ''),
        value: String(s.value ?? ''),
      }));
    }
    if (raw.bowlingFigures || (raw.wickets != null && raw.runsConceded != null && (raw.runs == null || Number(raw.wickets) >= 2))) {
      const w = Number(raw.wickets ?? 0);
      const rc = Number(raw.runsConceded ?? 0);
      const econ = raw.economy != null ? Number(raw.economy).toFixed(2) : '0.00';
      return [
        { label: 'WICKETS', value: String(w) },
        { label: 'RUNS', value: String(rc) },
        { label: 'ECONOMY', value: econ },
      ];
    }
    const r = Number(raw.runs ?? 0);
    const b = Number(raw.balls ?? 0);
    const sr = raw.strikeRate != null ? Number(raw.strikeRate).toFixed(1) : b > 0 ? ((r * 100) / b).toFixed(1) : '0.0';
    return [
      { label: 'RUNS', value: String(r) },
      { label: 'BALLS', value: String(b) },
      { label: 'STRIKE RATE', value: sr },
    ];
  }

  function normalizeAward(raw, idx) {
    return {
      title: String(raw.title ?? (idx === 0 ? 'Player of the Match' : 'Match Award')),
      playerId: Number(raw.playerId ?? raw.id ?? 0),
      playerName: String(raw.playerName ?? raw.name ?? ''),
      clubShortName: String(raw.clubShortName ?? raw.abbr ?? ''),
      summaryText: String(raw.summaryText ?? raw.awardFigures ?? raw.figures ?? ''),
      statStrip: formatAwardFigures(raw),
      isPrimaryPotm: idx === 0,
    };
  }

  function checkNextXIBlocked(state) {
    if (state.nextXIBlocked || state.teamRoom?.xiIssueBlocking) {
      return String(state.nextXIBlockingReason ?? state.teamRoom?.xiBlockingReason ?? 'Injured or incomplete XI for next match');
    }
    const roster = Array.isArray(state.userRoster) ? state.userRoster : [];
    const xiIds = Array.isArray(state.playingXIIds) ? state.playingXIIds.map(Number) : [];
    if (roster.length > 0 && xiIds.length > 0) {
      if (xiIds.length !== 11) return `Playing XI has ${xiIds.length}/11 players`;
      const byId = new Map(roster.map((p) => [Number(p.id ?? p.playerId), p]));
      const outCount = xiIds.filter((id) => {
        const p = byId.get(id);
        return p && (p.injuryStatus === 'OUT' || p.injuredOut || p.outInjured);
      }).length;
      if (outCount > 0) return `${outCount} injured OUT player(s) in XI`;
    }
    return null;
  }

  function buildMatchResultViewModel(overrideState) {
    const state = getState(overrideState);
    const r = state.matchResult || state.lastMatchResult || state.liveMatch || {};
    const userClubId = Number(state.userClubId ?? state.userClub?.id ?? 0);

    const isNoResult = Boolean(r.isNoResult || r.noResult || r.abandoned);
    const noScorebook = Boolean(isNoResult || r.noScorebook);
    const isFinals = Boolean(r.isFinals || r.stage === 'finals' || state.finals?.active || state.teamReturn === '@09');

    const winnerClub = isNoResult ? null : toClubRef(r.winnerClub || r.winner, userClubId);
    const toInningsCard = (inn) => {
      if (!inn) return null;
      const club = toClubRef(inn.club || inn.team || inn, userClubId);
      const runs = Number(inn.runs ?? 0);
      const wickets = Number(inn.wickets ?? 0);
      const oversText = String(inn.oversText ?? inn.overs ?? '20.0');
      const runRate = String(inn.runRate ?? inn.crr ?? '0.00');
      return { club, runs, wickets, oversText, runRate };
    };

    const homeInnings = toInningsCard(r.homeInnings || r.firstInnings);
    const awayInnings = toInningsCard(r.awayInnings || r.secondInnings);

    const rawSuperOvers = Array.isArray(r.superOver) ? r.superOver : Array.isArray(r.superOvers) ? r.superOvers : [];
    const superOver = rawSuperOvers.map((so, idx) => ({
      roundNumber: Number(so.roundNumber ?? idx + 1),
      firstBattingClub: toClubRef(so.firstBattingClub || so.team1, userClubId),
      firstScoreText: String(so.firstScoreText ?? so.score1 ?? ''),
      secondBattingClub: toClubRef(so.secondBattingClub || so.team2, userClubId),
      secondScoreText: String(so.secondScoreText ?? so.score2 ?? ''),
      outcomeText: String(so.outcomeText ?? so.summary ?? ''),
    }));

    const rawAwards = Array.isArray(r.awards)
      ? r.awards
      : r.potm
        ? [r.potm, ...(Array.isArray(r.secondaryAwards) ? r.secondaryAwards : [])]
        : [];
    const normalizedAwards = isNoResult ? [] : rawAwards.map(normalizeAward);
    const potm = normalizedAwards[0] || null;
    const secondaryAwards = normalizedAwards.slice(1);

    const xiBlockingReason = checkNextXIBlocked(state);
    const nextFx = r.upNext || state.nextFixture || null;
    const upNext = nextFx
      ? {
          roundLabel: String(nextFx.roundLabel ?? `UP NEXT • ROUND ${Number(nextFx.round ?? Number(r.round ?? 1) + 1)}`),
          opponentName: String(nextFx.opponentName ?? nextFx.opponent?.name ?? 'TBD'),
          opponentShortName: String(nextFx.opponentShortName ?? nextFx.opponent?.shortName ?? ''),
          homeAway: nextFx.homeAway === 'AWAY' || nextFx.isAway ? 'AWAY' : 'HOME',
          venue: String(nextFx.venue ?? nextFx.ground ?? 'TBD'),
          xiBlockingReason,
        }
      : null;

    let continuationRoute = '@06';
    let continuationLabel = r.isSeasonFinale ? 'League Wrap-Up' : 'Next Match';
    let primaryAction = { type: 'CONTINUE_SEASON_HUB' };

    if (xiBlockingReason) {
      continuationRoute = '@05';
      continuationLabel = 'Set Next XI';
      primaryAction = { type: 'CONTINUE_SET_NEXT_XI' };
    } else if (isFinals) {
      continuationRoute = '@09';
      continuationLabel = 'Back to Finals';
      primaryAction = { type: 'CONTINUE_BACK_TO_FINALS' };
    }

    const matchId = String(r.matchId ?? `${state.year ?? 2008}/r${r.round ?? 1}/result`);
    const actions = [primaryAction];
    if (!noScorebook) {
      actions.push({ type: 'OPEN_FULL_SCORECARD', matchId });
    }
    normalizedAwards.forEach((aw) => {
      if (aw.playerId > 0) {
        actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId: aw.playerId });
      }
    });

    return {
      year: Number(state.year ?? 2008),
      round: Number(r.round ?? 1),
      stageLabel: String(r.stageLabel ?? (isFinals ? 'Finals Series' : `Round ${Number(r.round ?? 1)}`)),
      matchId,
      venue: String(r.venue ?? r.ground ?? 'MCG'),
      resultHeadline: isNoResult
        ? String(r.resultHeadline ?? 'Match Abandoned — No Result')
        : String(r.resultHeadline ?? r.marginText ?? 'Match Completed'),
      marginText: isNoResult
        ? String(r.noResultReason ?? 'Washout — 1 point each')
        : String(r.marginText ?? r.resultHeadline ?? ''),
      winnerClub,
      winnerClubDetails: winnerClub,
      isNoResult,
      noScorebook,
      noResultReason: isNoResult ? String(r.noResultReason ?? 'Abandoned due to rain') : null,
      homeInnings,
      awayInnings,
      superOver,
      potm,
      secondaryAwards,
      upNext,
      continuationRoute,
      continuationLabel,
      primaryAction,
      actions,
    };
  }

  function dispatchMatchResultAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Match Result action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildMatchResultViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'OPEN_FULL_SCORECARD') return a.matchId === action.matchId;
      if (action.type === 'OPEN_PLAYER_DOSSIER') return a.playerId === action.playerId;
      return true;
    });

    if (!allowed) {
      throw new Error(`Illegal Match Result action ${action.type}`);
    }

    if (typeof engineOverride?.applyMatchResultAction === 'function') {
      engineOverride.applyMatchResultAction(action);
      return { ok: true };
    }

    switch (action.type) {
      case 'CONTINUE_SET_NEXT_XI':
        if (X?.dispatch) X.dispatch('team');
        break;
      case 'CONTINUE_SEASON_HUB':
        if (X?.dispatch) X.dispatch('season');
        break;
      case 'CONTINUE_BACK_TO_FINALS':
        if (X?.dispatch) X.dispatch('postSeason');
        break;
      case 'OPEN_FULL_SCORECARD':
        if (typeof window !== 'undefined' && window.GCCScorecards?.dispatch) {
          window.GCCScorecards.dispatch({ type: 'OPEN_SCORECARD', matchId: action.matchId });
        } else if (X?.dispatch) {
          X.dispatch('scorecard', [action.matchId]);
        }
        break;
      case 'OPEN_PLAYER_DOSSIER':
        if (X?.dispatch) X.dispatch('player', [action.playerId]);
        break;
      default:
        return { ok: false, error: `Unhandled Match Result action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCMatchResult = {
      buildMatchResultViewModel,
      dispatchMatchResultAction,
      model: buildMatchResultViewModel,
      dispatch: dispatchMatchResultAction,
    };
  }
})();
