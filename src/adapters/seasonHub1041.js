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

  function toClubRef(state, c) {
    const r = window.GCCClubResolver.resolveClub(state, c);
    return { id: r.id, abbr: r.abbr, name: r.name, shortName: r.shortName, isUser: r.isUser };
  }

  function ordinalLabel(n) {
    const value = Number(n);
    const rem100 = value % 100;
    if (rem100 >= 11 && rem100 <= 13) return `${value}th`;
    return `${value}${({ 1: 'st', 2: 'nd', 3: 'rd' }[value % 10] || 'th')}`;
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
    return window.GCCClubResolver?.userClub(state) || state.userClub || null;
  }

  function resolveRoster(state) {
    const abbr = window.GCCClubResolver?.userClub(state)?.abbr || state.userClub?.abbr;
    const ids = abbr && state.teams ? state.teams[abbr] : null;
    if (!Array.isArray(ids)) return [];
    const pool = Array.isArray(state.pool) ? state.pool : [];
    const byId = new Map(pool.map((pl) => [Number(pl.id ?? pl.playerId), pl]));
    return ids.map((id) => (typeof id === 'object' ? id : byId.get(Number(id)) || { id: Number(id) }));
  }

  function xiIds(state) {
    const raw = Array.isArray(state.xi) && state.xi.length ? state.xi
      : Array.isArray(state.battingOrder) ? state.battingOrder : [];
    return raw.map(Number);
  }

  // Engine ownership: on the live state, GCC8.read.xiProblem() is the
  // eligibility decision. The structural branch below only serves synthetic
  // override models in tests, where the live engine read would describe a
  // different save; it checks recorded XI size/injury status, no thresholds.
  function evaluateXIReadiness(state, roster, isLiveState) {
    if (isLiveState && typeof window !== 'undefined') {
      try {
        const problem = String(window.GCC8?.read?.xiProblem?.() || '');
        return { xiReady: !problem, reason: problem || null };
      } catch { /* fall through to structural read */ }
    }
    const byId = new Map(roster.map((pl) => [Number(pl.id ?? pl.playerId), pl]));
    const listedIds = xiIds(state);
    if (new Set(listedIds).size !== listedIds.length) {
      return { xiReady: false, reason: 'Your XI contains a duplicate selection. Reset it before the next match.' };
    }
    const rawIds = listedIds.filter((id) => byId.has(id));
    if (rawIds.length !== 11) {
      return {
        xiReady: false,
        reason: rawIds.length < 11 ? `Select ${11 - rawIds.length} more player(s) in Playing XI` : 'Playing XI exceeds 11 players',
      };
    }
    const injuries = state.dynasty?.injuries || {};
    const injuredCount = rawIds.filter((id) => String(injuries[id]?.status || '').toUpperCase() === 'OUT').length;
    if (injuredCount > 0) {
      return { xiReady: false, reason: `${injuredCount} injured OUT player(s) in Playing XI` };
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
    const userAbbr = userClubObj?.abbr ?? state.userClub?.abbr ?? null;
    const roster = resolveRoster(state);
    const xiSet = new Set(xiIds(state));

    const isLiveForStandings = !overrideState || (typeof window !== 'undefined' && overrideState === window.GCC?.state);
    let tableRows = null;
    if (isLiveForStandings && typeof window !== 'undefined') {
      try {
        const engineRows = window.GCC8?.read?.standings?.();
        if (Array.isArray(engineRows)) tableRows = engineRows;
      } catch { /* synthetic fallback below */ }
    }
    if (!tableRows) {
      const rawRows = state.table && typeof state.table === 'object' && !Array.isArray(state.table)
        ? Object.values(state.table) : [];
      // Synthetic models only: mirror engine standings order pts, wins, NRR.
      tableRows = rawRows.slice().sort((a, b) =>
        (Number(b.pts ?? b.points ?? 0) - Number(a.pts ?? a.points ?? 0))
        || (Number(b.w ?? b.won ?? 0) - Number(a.w ?? a.won ?? 0))
        || (Number(b.nrr ?? 0) - Number(a.nrr ?? 0)));
    }
    const standings = tableRows
      .map((row, idx) => {
        const club = toClubRef(state, row.club || row);
        return {
          position: idx + 1,
          club,
          played: Number(row.played ?? row.p ?? 0),
          won: Number(row.won ?? row.w ?? 0),
          lost: Number(row.lost ?? row.l ?? 0),
          tied: Number(row.tied ?? row.t ?? 0),
          noResult: Number(row.noResult ?? row.nr ?? 0),
          nrr: typeof row.nrr === 'string' ? row.nrr : formatNrr(row.nrr ?? 0),
          points: Number(row.points ?? row.pts ?? 0),
          qualified: row.qualified != null ? Boolean(row.qualified) : null,
        };
      });

    const rawSchedule = Array.isArray(state.schedule) ? state.schedule : [];
    const results = Array.isArray(state.results) ? state.results : [];
    let foundNext = false;
    const fixtures = rawSchedule.map((fx, idx) => {
      const round = Number(fx.round ?? idx + 1);
      const homeClub = toClubRef(state, fx.home || fx.homeClub || { abbr: fx.homeAbbr, name: fx.homeName });
      const awayClub = toClubRef(state, fx.away || fx.awayClub || { abbr: fx.awayAbbr, name: fx.awayName });
      const res = fx.result || (Array.isArray(results) ? results.find((r) => Number(r.round) === round) : null);
      const completed = Boolean(fx.played || res || (state.round != null && round <= Number(state.round) && state.fullSchedule?.length));
      let status = 'upcoming';
      if (completed) {
        status = 'completed';
      } else if (!foundNext) {
        status = 'next';
        foundNext = true;
      }
      const matchId = res?.matchId ?? fx.matchId ?? null;
      const scoreAvailable = Boolean(completed && (res?.scorecard || res?.scoreAvailable || fx.scoreAvailable));
      // v10.38: compose the recorded winner with the recorded margin
      // fragment ("by 85 runs") instead of showing the fragment alone;
      // won is read from the recorded winner, never inferred from scores.
      const abandoned = Boolean(completed && (res?.abandoned || res?.isNoResult || res?.noResult || res?.status === 'noResult' || fx.abandoned || fx.noResult));
      const winnerAbbr = abandoned ? null : res?.winner?.abbr ?? res?.winnerAbbr ?? null;
      const margin = res?.marginText ?? res?.headline ?? fx.resultText ?? null;
      const winnerName = winnerAbbr
        ? (winnerAbbr === homeClub.abbr ? homeClub.name : winnerAbbr === awayClub.abbr ? awayClub.name : winnerAbbr)
        : null;
      return {
        round,
        homeClub,
        awayClub,
        ground: String(fx.ground ?? fx.venue ?? fx.home?.ground ?? ''),
        status,
        resultText: abandoned
          ? String(res?.noResultReason ?? margin ?? 'Abandoned — no result')
          : completed
            ? String(winnerName && margin && !String(margin).includes(winnerName)
              ? `${winnerName} won ${margin}` : margin ?? 'Completed')
            : null,
        won: completed
          ? (res?.won != null ? Boolean(res.won) : winnerAbbr && userAbbr ? winnerAbbr === userAbbr : null)
          : null,
        noResult: abandoned,
        abandoned,
        scoreAvailable,
        matchId: scoreAvailable ? matchId : null,
      };
    });

    const completedCount = fixtures.filter((f) => f.status === 'completed').length;
    const totalRounds = fixtures.length > 0 ? fixtures.length : TOTAL_ROUNDS;
    const nextFx = fixtures.find((f) => f.status === 'next') || null;
    const currentRound = nextFx ? nextFx.round : totalRounds;
    const isSeasonComplete = totalRounds > 0 && completedCount >= totalRounds;

    const isLiveState = !overrideState || (typeof window !== 'undefined' && overrideState === window.GCC?.state);
    // Engine ownership: live allowance is the engine read alone.
    const tradesRemaining = (() => {
      if (year <= 2008) return 0;
      // Engine owns the allowance: GCC8.read.tradeAllowance() applies
      // any recorded custom cap and the transaction-ledger fallback
      // (seasonTradeCounts) itself. The adapter never recomputes it live.
      if (isLiveState && typeof window !== 'undefined') {
        try {
          const allowance = Number(window.GCC8?.read?.tradeAllowance?.());
          if (Number.isFinite(allowance)) return Math.max(0, allowance);
        } catch { /* fall through to recorded ledger */ }
      }
      const recorded = state.tradesRemaining ?? state.offseason?.tradesRemaining;
      if (recorded != null && Number.isFinite(Number(recorded))) {
        return Math.max(0, Number(recorded));
      }
      // Synthetic override models only (live engine read above describes
      // a different save): recorded custom cap minus recorded deals,
      // with the same transaction-ledger fallback the engine uses when
      // tradeDealsByYear was never stored.
      const capRaw = state.tradeAllowance ?? state.customTradeAllowance
        ?? state.dynasty?.tradeAllowance
        ?? state.dynasty?.tradeAllowanceByYear?.[year]?.[userAbbr]
        ?? state.dynasty?.tradeAllowanceByYear?.[year];
      const capNum = typeof capRaw === 'number'
        ? capRaw
        : typeof capRaw === 'string' && capRaw.trim() !== '' ? Number(capRaw) : NaN;
      const cap = Number.isFinite(capNum) ? Math.max(0, Math.floor(capNum)) : 2;
      const saved = state.dynasty?.tradeDealsByYear?.[year];
      let deals;
      if (saved) {
        deals = Number(saved[userAbbr] ?? 0);
      } else {
        deals = 0;
        for (const t of state.dynasty?.transactions || []) {
          if (t.year !== year || t.type !== 'TRADE') continue;
          const pair = /^(\S+) and (\S+) make a deal$/.exec(t.title || '');
          const one = /^(\S+) acquire /.exec(t.title || '');
          const other = / → ([^ ·]+)(?: ·|$)/.exec(t.detail || '');
          const clubs = pair ? [pair[1], pair[2]]
            : one && other ? [one[1], other[1]] : [];
          if (clubs.includes(userAbbr) && state.teams?.[userAbbr]) deals += 1;
        }
        if (state.dynasty?.midseasonDone?.[year]) deals = Math.max(1, deals);
      }
      return Math.max(0, cap - (Number.isFinite(deals) ? deals : 0));
    })();
    const xiReadiness = evaluateXIReadiness(state, roster, isLiveState);
    const canEditXI = !isSeasonComplete || xiReadiness.xiReady === false;
    // Mirror the engine trade bind: mid-season window is year > 2008,
    // state.round < 3, allowance remaining. currentRound is the next
    // fixture round, so it stands in only when state.round is absent.
    const engineRound = Number.isFinite(Number(state.round)) && state.round != null
      ? Number(state.round) : currentRound - 1;
    const canOpenTrades = !isSeasonComplete && year > 2008
      && engineRound < 3 && tradesRemaining > 0;
    const nextMatch = !isSeasonComplete && nextFx
      ? {
          round: nextFx.round,
          opponent: nextFx.homeClub.abbr === userAbbr ? nextFx.awayClub : nextFx.homeClub,
          homeAway: nextFx.homeClub.abbr === userAbbr ? 'HOME' : 'AWAY',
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
    // Engine ownership: finals qualification is an engine decision.
    // Live, consume GCC8.read.finalsQualification() only; synthetic
    // override models may carry the recorded decision explicitly.
    // The adapter never compares a ladder position to a qualifier count.
    const qualifiedTopFour = (() => {
      if (typeof window !== 'undefined') {
        try {
          const decision = window.GCC8?.read?.finalsQualification?.(isLiveState ? undefined : state);
          if (decision === true || decision === false || decision === null) return decision;
        } catch { /* fall through to recorded decision */ }
      }
      const recorded = state.finals?.qualifiedTopFour ?? state.qualifiedTopFour;
      return recorded == null ? null : Boolean(recorded);
    })();

    // Engine owns the qualifier cut. The adapter consumes it for the
    // ladder mini/brief display only and never decides qualification.
    const finalsCut = (() => {
      if (typeof window !== 'undefined') {
        try {
          const n = Math.floor(Number(window.GCC8?.read?.finalsQualifiers?.()));
          if (Number.isFinite(n) && n > 0) return n;
        } catch { /* fall through to engine rules */ }
        try {
          const n = Math.floor(Number(window.GCC_RATINGS?.xiRules?.()?.finalsQualifiers));
          if (Number.isFinite(n) && n > 0) return n;
        } catch { /* fall back below */ }
      }
      return 4;
    })();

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

    // Engine truth: state.playerSeasonStats is a dict by player id with raw
    // counts; there is no state.seasonStats batting/bowling array.
    const pss = state.playerSeasonStats && typeof state.playerSeasonStats === 'object' ? state.playerSeasonStats : {};
    const poolById = new Map((Array.isArray(state.pool) ? state.pool : []).map((pl) => [Number(pl.id ?? pl.playerId), pl]));
    const clubOf = {};
    if (state.teams && typeof state.teams === 'object') {
      Object.entries(state.teams).forEach(([abbr, ids]) => {
        (Array.isArray(ids) ? ids : []).forEach((id) => { clubOf[Number(id?.id ?? id)] = abbr; });
      });
    }
    const statRows = Object.entries(pss).map(([id, st]) => {
      const pid = Number(id);
      const pl = poolById.get(pid) || {};
      return { pid, st: st || {}, name: String(pl.name ?? ''), abbr: clubOf[pid] ?? pl.draftedBy ?? '' };
    }).filter((r) => statsScope === 'league-leaders' || r.abbr === userAbbr);
    const battingStats = statRows.filter((r) => Number(r.st.innings ?? 0) > 0).map((r) => ({
      playerId: r.pid,
      name: r.name,
      clubShortName: window.GCCClubResolver?.resolveClub(state, r.abbr)?.abbr || String(r.abbr ?? ''),
      matches: Number(r.st.matches ?? 0),
      innings: Number(r.st.innings ?? 0),
      runs: Number(r.st.runs ?? 0),
      average: Number(r.st.outs ?? 0) > 0 ? formatRate(Number(r.st.runs ?? 0) / Number(r.st.outs)) : null,
      strikeRate: Number(r.st.balls ?? 0) > 0 ? formatRate((Number(r.st.runs ?? 0) / Number(r.st.balls)) * 100) : null,
      highScore: r.st.bestRuns != null ? String(r.st.bestRuns) : '—',
      // Engine truth: playerSeasonStats and archived season stats record
      // aggregate counts only (matches, innings, runs, balls, outs, fours,
      // sixes, wickets, bowlBalls, runsConceded, bestRuns, bestWickets,
      // bestBowlingRuns). There is no persisted 50s/100s milestone count,
      // so expose unknown (null) instead of fabricated zeros.
      fifties: null,
      hundreds: null,
    })).sort((a, b) => b.runs - a.runs);
    const bowlingStats = statRows.filter((r) => Number(r.st.bowlBalls ?? 0) > 0).map((r) => {
      const balls = Number(r.st.bowlBalls ?? 0);
      return {
        playerId: r.pid,
        name: r.name,
        clubShortName: window.GCCClubResolver?.resolveClub(state, r.abbr)?.abbr || String(r.abbr ?? ''),
        matches: Number(r.st.matches ?? 0),
        overs: `${Math.floor(balls / 6)}.${balls % 6}`,
        wickets: Number(r.st.wickets ?? 0),
        economy: balls > 0 ? formatRate(Number(r.st.runsConceded ?? 0) / (balls / 6)) : null,
        average: Number(r.st.wickets ?? 0) > 0 ? formatRate(Number(r.st.runsConceded ?? 0) / Number(r.st.wickets)) : null,
        bestFigures: r.st.bestWickets != null ? `${r.st.bestWickets}/${r.st.bestBowlingRuns ?? '—'}` : '—',
      };
    }).sort((a, b) => b.wickets - a.wickets);

    const squadInfo = {
      roster: roster.map((p) => {
        const pid = Number(p.id ?? p.playerId);
        const injured = String(state.dynasty?.injuries?.[pid]?.status || '').toUpperCase() === 'OUT';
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

    // v10.38 Season Hub density: next fixtures, last results, ladder mini
    // and a manager brief, all read from recorded engine state above
    // (schedule, results, table, XI readiness, injuries). Nothing here
    // computes qualification or invents a statistic; gaps are plain
    // points differences between recorded ladder rows.
    const nextFixtures = fixtures
      .filter((f) => f.status === 'next' || f.status === 'upcoming')
      .slice(0, 3)
      .map((f) => ({
        round: f.round,
        opponent: f.homeClub.abbr === userAbbr ? f.awayClub : f.homeClub,
        homeAway: f.homeClub.abbr === userAbbr ? 'HOME' : 'AWAY',
        ground: f.ground,
        status: f.status,
      }));
    const lastResults = completedFixtures.slice(-3).reverse().map((f) => ({
      round: f.round,
      matchTitle: `${f.homeClub.name} vs ${f.awayClub.name}`,
      headline: f.resultText || 'Match completed',
      won: f.won,
      noResult: f.noResult,
      abandoned: f.abandoned,
    }));
    const ladderMini = standings.slice(0, finalsCut);
    if (userStanding && userStanding.position > finalsCut) ladderMini.push(userStanding);
    const briefLines = [];
    briefLines.push({
      label: 'XI',
      text: xiReadiness.xiReady ? ('Playing XI ready' + ((()=>{try{const a=isLiveState?String(window.GCC8?.read?.xiAdvisory?.()||''):String(state.xiAdvisory||'');return a?' — '+a:''}catch{return ''}})())) : xiReadiness.reason || 'Playing XI incomplete',
    });
    if (userStanding) {
      const lastQualifier = standings[finalsCut - 1];
      const firstChaser = standings[finalsCut];
      let gapText = '';
      if (userStanding.position <= finalsCut && firstChaser) {
        const gap = userStanding.points - firstChaser.points;
        const boundary = ordinalLabel(finalsCut + 1);
        gapText = gap > 0 ? ` · ${gap} pt${gap === 1 ? '' : 's'} clear of ${boundary}` : ` · level with ${boundary}`;
      } else if (userStanding.position > finalsCut && lastQualifier) {
        const gap = lastQualifier.points - userStanding.points;
        const boundary = ordinalLabel(finalsCut);
        gapText = gap > 0 ? ` · ${gap} pt${gap === 1 ? '' : 's'} behind ${boundary}` : ` · level with ${boundary}`;
      }
      briefLines.push({
        label: 'Ladder',
        text: `${userStanding.position}${userStanding.position === 1 ? 'st' : userStanding.position === 2 ? 'nd' : userStanding.position === 3 ? 'rd' : 'th'} · ${userStanding.won}-${userStanding.lost} · ${userStanding.points} pts${gapText}`,
      });
    }
    if (nextMatch) {
      briefLines.push({
        label: 'Next',
        text: `Rd ${nextMatch.round} vs ${nextMatch.opponent.name} (${nextMatch.homeAway === 'HOME' ? 'Home' : 'Away'})${nextMatch.ground ? ` · ${nextMatch.ground}` : ''}`,
      });
    }
    // No Finals/Last lines: the main panel CTA copy and the Last Match
    // rail panel already carry those; the brief must not duplicate them.
    const injuredOut = roster.filter(
      (p) => String(state.dynasty?.injuries?.[Number(p.id ?? p.playerId)]?.status || '').toUpperCase() === 'OUT',
    ).length;
    if (injuredOut > 0) {
      briefLines.push({ label: 'Injuries', text: `${injuredOut} squad player${injuredOut === 1 ? '' : 's'} OUT` });
    }
    briefLines.push({ label: 'Trades', text: `${tradesRemaining} remaining` });
    const hubBrief = { nextFixtures, lastResults, ladderMini, managerBrief: briefLines };

    return {
      year,
      hubBrief,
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
    // Engine dispatch returns false when a bind rejects the action
    // (wrong view, closed window, failed assert); never report ok:true
    // for a rejected engine command.
    const runEngine = (name, args) => {
      if (typeof X?.dispatch !== 'function') return false;
      return X.dispatch(name, args) !== false;
    };
    let engineOk = true;
    switch (action.type) {
      case 'SELECT_TAB':
        state.seasonHub.activeTab = action.tab;
        break;
      case 'SET_STATS_SCOPE':
        state.seasonHub.statsScope = action.scope;
        break;
      case 'OPEN_EDIT_XI':
        engineOk = runEngine('editXI'); // engine bind editXI from season/finals; 'team' only from draft/team
        break;
      case 'OPEN_TRADE_DESK':
        // Mid-season flag: without [true] the engine bind treats this as
        // the off-season desk and rejects it outside market/lottery.
        engineOk = runEngine('trade', [true]);
        break;
      case 'PREPARE_AND_PLAY':
        engineOk = vm.nextMatch && !vm.nextMatch.xiReady
          ? runEngine('editXI')
          : runEngine('prepare'); // engine bind; no 'preMatch' dispatch exists
        break;
      case 'ENTER_FINALS':
      case 'OPEN_SEASON_REVIEW':
        // 'review' bind is finals-only (asserts Grand Final done); from the
        // season view the engine entry is postSeason, which routes to review.
        engineOk = runEngine('postSeason');
        break;
      case 'OPEN_SCORECARD':
        if (typeof window !== 'undefined' && window.GCCScorecards?.dispatch) {
          engineOk = window.GCCScorecards.dispatch(
            { type: 'OPEN_SCORECARD', matchId: action.matchId })?.ok !== false;
        } else {
          engineOk = runEngine('scorecard', [action.matchId]);
        }
        break;
      case 'OPEN_PLAYER_DOSSIER':
        engineOk = runEngine('player', [action.playerId]);
        break;
      default:
        return { ok: false, error: `Unhandled Season Hub action: ${action.type}` };
    }

    if (!engineOk) {
      return { ok: false, error: `Engine rejected Season Hub action: ${action.type}` };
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
