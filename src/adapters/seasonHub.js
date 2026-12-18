(function () {
  const TOTAL_ROUNDS = 14;
  const VALID_TABS = ['overview', 'fixtures', 'standings', 'statistics', 'squad-info'];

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

  function formatNrr(val) {
    if (val == null || Number.isNaN(Number(val))) return '0.000';
    const n = Number(val);
    return (n >= 0 ? '+' : '') + n.toFixed(3);
  }

  function formatRate(val) {
    if (val == null || !Number.isFinite(Number(val))) return null;
    return Number(val).toFixed(2);
  }

  function resolveUserClub(state) {
    const uid = state.userClubId ?? state.userClub?.id;
    if (Array.isArray(state.clubs) && uid != null) {
      return state.clubs.find((c) => Number(c.id) === Number(uid)) || state.clubs[0] || null;
    }
    return state.userClub || null;
  }

  function resolveRoster(state) {
    if (Array.isArray(state.userRoster)) return state.userRoster;
    const club = resolveUserClub(state);
    if (club && Array.isArray(club.roster)) return club.roster;
    return [];
  }

  function evaluateXIReadiness(state, roster) {
    const byId = new Map(roster.map((p) => [Number(p.id ?? p.playerId), p]));
    const rawIds = Array.isArray(state.playingXIIds)
      ? state.playingXIIds.map(Number).filter((id) => byId.has(id))
      : roster.filter((p) => p.inXI || p.selected).map((p) => Number(p.id ?? p.playerId));

    if (rawIds.length !== 11) {
      return {
        xiReady: false,
        reason: rawIds.length < 11 ? `Select ${11 - rawIds.length} more player(s) in Playing XI` : 'Playing XI exceeds 11 players',
      };
    }
    const injuredCount = rawIds.filter((id) => {
      const p = byId.get(id);
      return p && (p.injuryStatus === 'OUT' || p.injuredOut || p.outInjured);
    }).length;
    if (injuredCount > 0) {
      return {
        xiReady: false,
        reason: `${injuredCount} injured OUT player(s) in Playing XI`,
      };
    }
    return { xiReady: true, reason: null };
  }

  function buildSeasonHubViewModel(overrideState) {
    const state = getState(overrideState);
    const hub = state.seasonHub || {};
    const activeTab = VALID_TABS.includes(hub.activeTab) ? hub.activeTab : 'overview';
    const statsScope = hub.statsScope === 'league-leaders' ? 'league-leaders' : 'my-players';
    const year = Number(state.year ?? 2008);
    const clubs = Array.isArray(state.clubs) ? state.clubs : [];
    const userClubObj = resolveUserClub(state);
    const userClubId = Number(userClubObj?.id ?? state.userClubId ?? 0);
    const roster = resolveRoster(state);
    const xiSet = new Set(
      (Array.isArray(state.playingXIIds)
        ? state.playingXIIds
        : roster.filter((p) => p.inXI || p.selected).map((p) => p.id ?? p.playerId)
      ).map(Number)
    );

    const rawLadder = Array.isArray(state.ladder) ? state.ladder : clubs;
    const standings = rawLadder.map((row, idx) => {
      const clubObj = row.club || row;
      const club = toClubRef(clubObj, userClubId);
      const pos = Number(row.position ?? idx + 1);
      return {
        position: pos,
        club,
        played: Number(row.played ?? row.p ?? 0),
        won: Number(row.won ?? row.w ?? 0),
        lost: Number(row.lost ?? row.l ?? 0),
        tied: Number(row.tied ?? row.t ?? 0),
        noResult: Number(row.noResult ?? row.nr ?? 0),
        nrr: typeof row.nrr === 'string' ? row.nrr : formatNrr(row.nrr ?? row.netRunRate ?? 0),
        points: Number(row.points ?? row.pts ?? 0),
        qualified: Boolean(row.qualified ?? pos <= 4),
      };
    });

    const rawSchedule = Array.isArray(state.schedule) ? state.schedule : [];
    const results = Array.isArray(state.results) ? state.results : [];
    let foundNext = false;
    const fixtures = rawSchedule.map((fx, idx) => {
      const round = Number(fx.round ?? idx + 1);
      const homeClub = toClubRef(fx.home || fx.homeClub || { id: fx.homeId, name: fx.homeName, shortName: fx.homeAbbr }, userClubId);
      const awayClub = toClubRef(fx.away || fx.awayClub || { id: fx.awayId, name: fx.awayName, shortName: fx.awayAbbr }, userClubId);
      const res = fx.result || results.find((r) => Number(r.round) === round && (Number(r.home?.id) === userClubId || Number(r.away?.id) === userClubId || fx.played));
      const completed = Boolean(fx.played || res);
      let status = 'upcoming';
      if (completed) {
        status = 'completed';
      } else if (!foundNext) {
        status = 'next';
        foundNext = true;
      }
      const matchId = res?.matchId || (completed ? `${year}/r${round}/${homeClub.shortName}/${awayClub.shortName}` : null);
      const scoreAvailable = Boolean(completed && (res?.scorecard || res?.scoreAvailable || fx.scoreAvailable));
      return {
        round,
        homeClub,
        awayClub,
        ground: String(fx.ground ?? fx.venue ?? homeClub.name),
        status,
        resultText: completed ? String(res?.marginText ?? res?.headline ?? fx.resultText ?? 'Completed') : null,
        won: completed && res?.won != null ? Boolean(res.won) : null,
        noResult: Boolean(completed && (res?.noResult || fx.noResult)),
        scoreAvailable,
        matchId: scoreAvailable ? matchId : null,
      };
    });

    const completedCount = fixtures.filter((f) => f.status === 'completed').length;
    const totalRounds = fixtures.length > 0 ? fixtures.length : TOTAL_ROUNDS;
    const nextFx = fixtures.find((f) => f.status === 'next') || null;
    const currentRound = nextFx ? nextFx.round : totalRounds;
    const isSeasonComplete = totalRounds > 0 && completedCount >= totalRounds;

    const tradesRemaining = Number(state.tradesRemaining ?? state.offseason?.tradesRemaining ?? (year > 2008 && currentRound < 3 ? 2 : 0));
    const canEditXI = !isSeasonComplete || evaluateXIReadiness(state, roster).xiReady === false;
    const canOpenTrades = !isSeasonComplete && year > 2008 && currentRound < 3 && tradesRemaining > 0;

    const xiReadiness = evaluateXIReadiness(state, roster);
    const nextMatch = !isSeasonComplete && nextFx
      ? {
          round: nextFx.round,
          opponent: nextFx.homeClub.id === userClubId ? nextFx.awayClub : nextFx.homeClub,
          homeAway: nextFx.homeClub.id === userClubId ? 'HOME' : 'AWAY',
          ground: nextFx.ground,
          pitchTrait: String(state.nextFixture?.pitchTrait ?? 'Balanced'),
          weather: String(state.nextFixture?.weather ?? 'Clear'),
          xiReady: xiReadiness.xiReady,
          xiBlockingReason: xiReadiness.reason,
        }
      : null;

    const completedFixtures = fixtures.filter((f) => f.status === 'completed');
    const latestFx = completedFixtures[completedFixtures.length - 1] || null;
    const lastResult = latestFx
      ? {
          round: latestFx.round,
          matchTitle: `${latestFx.homeClub.name} vs ${latestFx.awayClub.name}`,
          headline: latestFx.resultText || 'Match completed',
          scoreAvailable: latestFx.scoreAvailable,
          matchId: latestFx.matchId,
        }
      : null;

    const userStanding = standings.find((s) => s.club.isUser) || null;
    const qualifiedTopFour = Boolean(userStanding ? userStanding.position <= 4 : Number(state.regularSeasonPosition ?? 99) <= 4);

    let primaryRoute = null;
    let primaryLabel = null;
    if (isSeasonComplete) {
      if (!xiReadiness.xiReady) {
        primaryRoute = '@05';
        primaryLabel = 'Fix Playing XI';
      } else if (qualifiedTopFour) {
        primaryRoute = '@09';
        primaryLabel = 'Enter Finals';
      } else {
        primaryRoute = '@10';
        primaryLabel = 'Season Review';
      }
    }

    const postSeason = {
      isSeasonComplete,
      qualifiedTopFour,
      xiIssueBlocking: isSeasonComplete && !xiReadiness.xiReady,
      xiBlockingReason: isSeasonComplete && !xiReadiness.xiReady ? xiReadiness.reason : null,
      primaryRoute,
      primaryLabel,
    };

    const rawBatting = Array.isArray(state.seasonStats?.batting) ? state.seasonStats.batting : [];
    const rawBowling = Array.isArray(state.seasonStats?.bowling) ? state.seasonStats.bowling : [];
    const filterScope = (row) => statsScope === 'league-leaders' || Number(row.clubId ?? row.teamId) === userClubId || Boolean(row.isUser);

    const battingStats = rawBatting.filter(filterScope).map((b) => ({
      playerId: Number(b.playerId ?? b.id),
      name: String(b.name ?? ''),
      clubShortName: String(b.clubShortName ?? b.abbr ?? ''),
      matches: Number(b.matches ?? b.m ?? 0),
      innings: Number(b.innings ?? b.inn ?? 0),
      runs: Number(b.runs ?? 0),
      average: formatRate(b.average ?? b.avg),
      strikeRate: formatRate(b.strikeRate ?? b.sr),
      highScore: String(b.highScore ?? b.hs ?? '0'),
      fifties: Number(b.fifties ?? b.f50 ?? 0),
      hundreds: Number(b.hundreds ?? b.f100 ?? 0),
    }));

    const bowlingStats = rawBowling.filter(filterScope).map((bw) => ({
      playerId: Number(bw.playerId ?? bw.id),
      name: String(bw.name ?? ''),
      clubShortName: String(bw.clubShortName ?? bw.abbr ?? ''),
      matches: Number(bw.matches ?? bw.m ?? 0),
      overs: String(bw.overs ?? '0.0'),
      wickets: Number(bw.wickets ?? 0),
      economy: formatRate(bw.economy ?? bw.econ),
      average: formatRate(bw.average ?? bw.avg),
      bestFigures: String(bw.bestFigures ?? bw.bbi ?? '0/0'),
    }));

    const squadInfo = {
      roster: roster.map((p) => {
        const pid = Number(p.id ?? p.playerId);
        const injured = Boolean(p.injuryStatus === 'OUT' || p.injuredOut || p.outInjured || p.injured);
        return {
          playerId: pid,
          name: String(p.name ?? ''),
          role: normalizeRole(p.role),
          ovr: Number(p.ovr ?? p.overall ?? 0),
          inXI: xiSet.has(pid),
          injured,
          ...(p.injuryLabel ? { injuryLabel: String(p.injuryLabel) } : {}),
          ...(p.form ? { form: String(p.form) } : {}),
        };
      }),
      groundName: String(userClubObj?.ground ?? state.homeGround ?? 'Home Ground'),
      pitchProfile: String(userClubObj?.pitchProfile ?? state.homePitchProfile ?? 'Balanced T20 Surface'),
      stories: Array.isArray(state.seasonStories) ? state.seasonStories.map(String) : [],
    };

    const actions = VALID_TABS.map((tab) => ({ type: 'SELECT_TAB', tab })).concat([
      { type: 'SET_STATS_SCOPE', scope: 'my-players' },
      { type: 'SET_STATS_SCOPE', scope: 'league-leaders' },
    ]);

    if (canEditXI) actions.push({ type: 'OPEN_EDIT_XI' });
    if (canOpenTrades) actions.push({ type: 'OPEN_TRADE_DESK' });

    if (!isSeasonComplete) {
      actions.push({ type: 'PREPARE_AND_PLAY' });
    } else if (primaryRoute === '@05') {
      actions.push({ type: 'OPEN_EDIT_XI' });
    } else if (primaryRoute === '@09') {
      actions.push({ type: 'ENTER_FINALS' });
    } else if (primaryRoute === '@10') {
      actions.push({ type: 'OPEN_SEASON_REVIEW' });
    }

    fixtures.forEach((f) => {
      if (f.scoreAvailable && f.matchId) {
        actions.push({ type: 'OPEN_SCORECARD', matchId: f.matchId });
      }
    });

    const dossierIds = new Set([
      ...roster.map((p) => Number(p.id ?? p.playerId)),
      ...battingStats.map((b) => b.playerId),
      ...bowlingStats.map((bw) => bw.playerId),
    ]);
    dossierIds.forEach((playerId) => {
      actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId });
    });

    return {
      year,
      currentRound,
      totalRounds,
      activeTab,
      statsScope,
      canEditXI,
      canOpenTrades,
      tradesRemaining,
      nextMatch,
      lastResult,
      postSeason,
      standings,
      fixtures,
      battingStats,
      bowlingStats,
      squadInfo,
      actions,
    };
  }

  function dispatchSeasonHubAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Season Hub action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildSeasonHubViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'SELECT_TAB') return a.tab === action.tab;
      if (action.type === 'SET_STATS_SCOPE') return a.scope === action.scope;
      if (action.type === 'OPEN_SCORECARD') return a.matchId === action.matchId;
      if (action.type === 'OPEN_PLAYER_DOSSIER') return a.playerId === action.playerId;
      return true;
    });

    if (!allowed) {
      throw new Error(`Illegal Season Hub action ${action.type}`);
    }

    if (typeof engineOverride?.applySeasonHubAction === 'function') {
      engineOverride.applySeasonHubAction(action);
      return { ok: true };
    }

    state.seasonHub = state.seasonHub || {};
    switch (action.type) {
      case 'SELECT_TAB':
        state.seasonHub.activeTab = action.tab;
        break;
      case 'SET_STATS_SCOPE':
        state.seasonHub.statsScope = action.scope;
        break;
      case 'OPEN_EDIT_XI':
        if (X?.dispatch) X.dispatch('team');
        break;
      case 'OPEN_TRADE_DESK':
        if (X?.dispatch) X.dispatch('trade');
        break;
      case 'PREPARE_AND_PLAY':
        if (vm.nextMatch && !vm.nextMatch.xiReady) {
          if (X?.dispatch) X.dispatch('team');
        } else if (typeof G?.openPreMatch === 'function') {
          G.openPreMatch();
        } else if (X?.dispatch) {
          X.dispatch('preMatch');
        }
        break;
      case 'ENTER_FINALS':
        if (X?.dispatch) X.dispatch('postSeason');
        break;
      case 'OPEN_SEASON_REVIEW':
        if (X?.dispatch) X.dispatch('review');
        break;
      case 'OPEN_SCORECARD':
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
        return { ok: false, error: `Unhandled Season Hub action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCSeasonHub = {
      buildSeasonHubViewModel,
      dispatchSeasonHubAction,
      model: buildSeasonHubViewModel,
      dispatch: dispatchSeasonHubAction,
    };
  }
})();
