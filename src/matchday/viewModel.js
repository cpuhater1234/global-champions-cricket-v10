/* Match-day slice step 1: view-model extracted verbatim from
   src/adapters/liveMatchday1038.js (the 10.55 in-game adapter).
   Dependencies are injected instead of read from window globals:
   deps.resolveClub(state, ref) (GCCClubResolver in game) and
   deps.getState() or deps.host.GCC.state fallback when no override
   state is supplied.
   No visual change; the frozen 10.55 playable is untouched and
   still runs the adapter. Equivalence is gated by
   tests/matchday_slice.py against the adapter. */
(function (root, factory) {
  const api = factory(root);
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.GCCMatchdayViewModel = api;
})(typeof window !== 'undefined' ? window : null, function (root) {
  function createMatchdayViewModel(deps) {
    const resolveClub = deps?.resolveClub ||
      ((state, c) => root.GCCClubResolver.resolveClub(state, c));
    const VALID_SPEEDS = [1, 2, 4, 8];

    function getState(overrideState) {
      if (overrideState) return overrideState;
      if (typeof deps?.getState === 'function') return deps.getState() || {};
      if (deps && deps.host != null) {
        const host = typeof deps.host === 'function' ? deps.host() : deps.host;
        return host?.GCC?.state || {};
      }
      return root?.GCC?.state || {};
    }

    function toClubRef(state, c) {
      const r = resolveClub(state, c);
      return { id: r.id, abbr: r.abbr, name: r.name, shortName: r.shortName, isUser: Boolean(c?.isUser || r.isUser) };
    }

  function formatOvers(balls, oversText) {
    if (typeof oversText === 'string' && oversText.length > 0) return oversText;
    const b = Math.max(0, Number(balls ?? 0));
    return `${Math.floor(b / 6)}.${b % 6}`;
  }

  function formatRate(runs, balls) {
    if (!balls || balls <= 0) return '0.00';
    return ((Number(runs) * 6) / Number(balls)).toFixed(2);
  }

  function resolvePowerplay(inn, isUserBatting, stage) {
    const balls = Number(inn.balls ?? 0);
    const oversCompleted = Math.floor(balls / 6);
    const surgeUsed = Boolean(inn.surgeUsed || inn.powerSurgeUsed);
    const surgeActive = Boolean(inn.surgeActive || inn.powerSurgeActive);
    const surgeStartOver = inn.surgeStartOver != null ? Number(inn.surgeStartOver) : null;
    const surgeEndOver = inn.surgeEndOver != null ? Number(inn.surgeEndOver) : (surgeStartOver != null ? surgeStartOver + 2 : null);

    if (stage === 'super-over' || stage === 'completed' || stage === 'innings-break') {
      return {
        status: surgeUsed ? 'used' : 'standard',
        label: stage === 'super-over' ? 'Super Over Field' : 'Standard Field',
        oversRemaining: 0,
        surgeStartOver,
        surgeEndOver,
        canActivateSurge: false,
        reserveMessage: null,
      };
    }

    if (oversCompleted < 4) {
      return {
        status: 'opening',
        label: 'Opening Powerplay (4 Overs)',
        oversRemaining: Math.max(1, 4 - oversCompleted),
        surgeStartOver,
        surgeEndOver,
        canActivateSurge: false,
        reserveMessage: '2-Over Power Surge unlocks at Over 11.0',
      };
    }

    if (surgeActive) {
      const endBall = (surgeEndOver ?? oversCompleted + 2) * 6;
      const remOvers = Math.max(1, Math.ceil((endBall - balls) / 6));
      return {
        status: 'surge-active',
        label: 'Power Surge Active (2 Overs)',
        oversRemaining: remOvers,
        surgeStartOver,
        surgeEndOver,
        canActivateSurge: false,
        reserveMessage: null,
      };
    }

    if (surgeUsed) {
      return {
        status: 'used',
        label: 'Power Surge Used',
        oversRemaining: 0,
        surgeStartOver,
        surgeEndOver,
        canActivateSurge: false,
        reserveMessage: null,
      };
    }

    const maxOvers = Number(inn.maxOvers ?? 20);
    if (oversCompleted < 10) {
      return {
        status: 'standard',
        label: 'Standard Field',
        oversRemaining: 0,
        surgeStartOver: null,
        surgeEndOver: null,
        canActivateSurge: false,
        reserveMessage: isUserBatting ? 'Available from Over 11' : null,
      };
    }

    const canActivate = Boolean(isUserBatting && oversCompleted >= 10 && oversCompleted <= maxOvers - 2);
    return {
      status: canActivate ? 'surge-available' : 'standard',
      label: canActivate ? 'Power Surge Available' : 'Standard Field',
      oversRemaining: 0,
      surgeStartOver: null,
      surgeEndOver: null,
      canActivateSurge: canActivate,
      reserveMessage: canActivate ? 'Trigger 2-over Power Surge now' : null,
    };
  }

  function buildLiveMatchdayViewModel(overrideState) {
    const state = getState(overrideState);
    const m = state.liveMatch || state.match || {};
    const userClubId = Number(state.userClubId ?? state.userClub?.id ?? 0);

    const battingClub = toClubRef(state, m.battingTeam || m.battingClub || { id: 1, name: 'Batting XI', shortName: 'BAT' });
    const bowlingClub = toClubRef(state, m.bowlingTeam || m.bowlingClub || { id: 2, name: 'Bowling XI', shortName: 'BWL' });

    const isSuperOver = Boolean(m.isSuperOver || m.stage === 'super-over');
    const isCompleted = Boolean(m.completed || m.isComplete || m.stage === 'completed');
    const isInningsBreak = Boolean(!isCompleted && (m.inningsBreak || m.stage === 'innings-break'));
    const inningsNum = Number(m.inningsNumber ?? m.innings ?? 1);

    let stage = 'first-innings';
    if (isCompleted) stage = 'completed';
    else if (isSuperOver) stage = 'super-over';
    else if (isInningsBreak) stage = 'innings-break';
    else if (inningsNum >= 2) stage = 'second-innings';

    const inn = m.currentInnings || m;
    const maxOvers = Number(inn.maxOvers ?? m.maxOvers ?? (isSuperOver ? 1 : 20));
    const balls = Number(inn.balls ?? 0);
    const runs = Number(inn.runs ?? 0);
    const wickets = Number(inn.wickets ?? 0);
    const oversText = formatOvers(balls, inn.oversText);

    const rawTarget = m.target ?? inn.target ?? (inningsNum >= 2 && m.firstInningsRuns != null ? Number(m.firstInningsRuns) + 1 : null);
    const target = rawTarget != null ? Number(rawTarget) : null;
    const maxBalls = maxOvers * 6;
    const ballsRemaining = target != null ? Math.max(0, maxBalls - balls) : null;
    const runsNeeded = target != null ? Math.max(0, target - runs) : null;
    const rrr = target != null && ballsRemaining > 0 ? formatRate(runsNeeded, ballsRemaining) : null;

    const isUserBatting = Boolean(battingClub.isUser);
    const isUserBowling = Boolean(bowlingClub.isUser);
    const powerplay = resolvePowerplay(inn, isUserBatting, stage);

    const rawSpeed = Number(m.simSpeed ?? 1);
    const simSpeed = VALID_SPEEDS.includes(rawSpeed) ? rawSpeed : 1;
    const isSimulating = Boolean(m.isSimulating);

    const bowlerOptions = (Array.isArray(m.bowlerOptions) ? m.bowlerOptions : []).map((b) => {
      const bBalls = Number(b.balls ?? 0);
      const bOvers = formatOvers(bBalls, b.overs);
      const bRuns = Number(b.runs ?? 0);
      const maxBowlerOvers = Number(b.maxOvers ?? (isSuperOver ? 1 : 4));
      const bowledLast = Boolean(b.bowledLastOver || Number(b.playerId ?? b.id) === Number(m.lastBowlerId));
      const maxedOut = bBalls >= maxBowlerOvers * 6;
      const eligible = Boolean(b.eligibleNextOver ?? (!bowledLast && !maxedOut));
      let reason = null;
      if (maxedOut) reason = `Quota complete (${maxBowlerOvers}.0 ov)`;
      else if (bowledLast) reason = 'Bowled previous over';
      return {
        playerId: Number(b.playerId ?? b.id),
        name: String(b.name ?? ''),
        overs: bOvers,
        maidens: Number(b.maidens ?? 0),
        runs: bRuns,
        wickets: Number(b.wickets ?? 0),
        economy: formatRate(bRuns, bBalls),
        maxOvers: maxBowlerOvers,
        eligibleNextOver: eligible,
        ineligibleReason: b.ineligibleReason ?? reason,
      };
    });

    const pendingBowlerSelection = Boolean(
      !isCompleted &&
      !isInningsBreak &&
      isUserBowling &&
      (m.pendingBowlerSelection || (balls > 0 && balls % 6 === 0 && balls < maxBalls && !m.currentBowler))
    );

    const strikers = (Array.isArray(m.strikers) ? m.strikers : []).map((s, idx) => {
      const sRuns = Number(s.runs ?? 0);
      const sBalls = Number(s.balls ?? 0);
      return {
        playerId: Number(s.playerId ?? s.id),
        name: String(s.name ?? ''),
        runs: sRuns,
        balls: sBalls,
        fours: Number(s.fours ?? 0),
        sixes: Number(s.sixes ?? 0),
        strikeRate: sBalls > 0 ? ((sRuns * 100) / sBalls).toFixed(1) : '0.0',
        onStrike: Boolean(s.onStrike ?? idx === 0),
      };
    });

    const cb = m.currentBowler;
    const currentBowler = cb
      ? {
          playerId: Number(cb.playerId ?? cb.id),
          name: String(cb.name ?? ''),
          overs: formatOvers(cb.balls, cb.overs),
          maidens: Number(cb.maidens ?? 0),
          runs: Number(cb.runs ?? 0),
          wickets: Number(cb.wickets ?? 0),
          economy: formatRate(cb.runs ?? 0, cb.balls ?? 0),
          maxOvers: Number(cb.maxOvers ?? (isSuperOver ? 1 : 4)),
          eligibleNextOver: true,
          ineligibleReason: null,
        }
      : null;

    const thisOver = (Array.isArray(m.thisOver) ? m.thisOver : []).map((pill, idx) => ({
      ballInOver: Number(pill.ballInOver ?? idx + 1),
      label: String(pill.label ?? pill.runs ?? '0'),
      runs: Number(pill.runs ?? 0),
      isWicket: Boolean(pill.isWicket || pill.label === 'W'),
      isBoundary: Boolean(pill.isBoundary || Number(pill.runs) === 4 || Number(pill.runs) === 6),
      isExtra: Boolean(pill.isExtra),
      isSurge: Boolean(pill.isSurge),
    }));

    const runWorm = (Array.isArray(m.runWorm) ? m.runWorm : []).map((pt, idx) => {
      const ov = Number(pt.over ?? idx + 1);
      const inSurge = Boolean(
        pt.inPowerSurge ||
        (powerplay.surgeStartOver != null && ov >= powerplay.surgeStartOver + 1 && ov <= (powerplay.surgeEndOver ?? powerplay.surgeStartOver + 2))
      );
      return {
        over: ov,
        firstInningsRuns: pt.firstInningsRuns != null ? Number(pt.firstInningsRuns) : null,
        secondInningsRuns: pt.secondInningsRuns != null ? Number(pt.secondInningsRuns) : null,
        wicket: Boolean(pt.wicket),
        inPowerplay: Boolean(pt.inPowerplay ?? ov <= 4),
        inPowerSurge: inSurge,
      };
    });

    // v10.38: compact worm sparkline read from the recorded run-worm
    // points only (second innings when present, else first). The full
    // worm stays behind its toggle; this is the above-the-fold summary.
    const sparkPoints = runWorm
      .map((pt) => ({
        over: pt.over,
        total: pt.secondInningsRuns != null ? pt.secondInningsRuns : pt.firstInningsRuns,
      }))
      .filter((pt) => pt.total != null);
    const wormSparkline = {
      points: sparkPoints,
      maxTotal: sparkPoints.length ? Math.max(...sparkPoints.map((pt) => pt.total)) : null,
      lastTotal: sparkPoints.length ? sparkPoints[sparkPoints.length - 1].total : null,
      wormDefaultCollapsed: true,
    };

    const rawEvents = Array.isArray(m.events) ? m.events : Array.isArray(m.commentary) ? m.commentary : [];
    const commentary = rawEvents.map((ev, idx) => ({
      id: String(ev.id ?? `ev-${idx}`),
      overBall: String(ev.overBall ?? ev.ball ?? ''),
      bowlerName: String(ev.bowlerName ?? ''),
      batterName: String(ev.batterName ?? ''),
      outcomeLabel: String(ev.outcomeLabel ?? ev.label ?? ''),
      text: String(ev.text ?? ev.commentary ?? ''),
      isWicket: Boolean(ev.isWicket),
      isBoundary: Boolean(ev.isBoundary),
      isSurge: Boolean(ev.isSurge),
    }));

    const matchId = String(m.matchId ?? `${state.year ?? 2008}/r${m.round ?? 1}/${battingClub.shortName}/${bowlingClub.shortName}`);
    const actions = [{ type: 'OPEN_FULL_SCORECARD' }];
    VALID_SPEEDS.forEach((speed) => actions.push({ type: 'SET_SIM_SPEED', speed }));

    if (isCompleted) {
      actions.push({ type: 'VIEW_MATCH_RESULT' });
    } else if (!isSimulating) {
      if (powerplay.canActivateSurge) {
        actions.push({ type: 'ACTIVATE_POWER_SURGE' });
      }
      if (pendingBowlerSelection) {
        bowlerOptions.forEach((b) => {
          if (b.eligibleNextOver) {
            actions.push({ type: 'SELECT_BOWLER', playerId: b.playerId });
          }
        });
      } else {
        actions.push({ type: 'PLAY_NEXT_BALL' });
        actions.push({ type: 'SIM_OVER' });
      }
      actions.push({ type: 'SIM_INNINGS' });
      actions.push({ type: 'SIM_MATCH' });
    }

    const dossierIds = new Set([
      ...strikers.map((s) => s.playerId),
      ...(currentBowler ? [currentBowler.playerId] : []),
      ...bowlerOptions.map((b) => b.playerId),
    ]);
    dossierIds.forEach((playerId) => actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId }));

    return {
      year: Number(state.year ?? 2008),
      round: Number(m.round ?? 1),
      matchId,
      venue: String(m.venue ?? m.ground ?? 'MCG'),
      pitchTrait: String(m.pitchTrait ?? 'Balanced'),
      weather: String(m.weather ?? 'Clear'),
      stage,
      isUserBatting,
      isUserBowling,
      isSimulating,
      simSpeed,
      battingClub,
      bowlingClub,
      runs,
      wickets,
      oversText,
      maxOvers,
      crr: formatRate(runs, balls),
      target,
      runsNeeded,
      ballsRemaining,
      rrr,
      firstInningsSummary: m.firstInningsSummary ? String(m.firstInningsSummary) : null,
      resultHeadline: isCompleted ? String(m.resultHeadline ?? m.marginText ?? 'Match Completed') : null,
      powerplay,
      conditions: {
        isSuperOver,
        superOverRound: Number(m.superOverRound ?? (isSuperOver ? 1 : 0)),
        rainInterrupted: Boolean(m.rainInterrupted),
        rainBannerText: m.rainInterrupted ? String(m.rainBannerText ?? 'Rain delay — DLS revised target active') : null,
        revisedTarget: m.revisedTarget != null ? Number(m.revisedTarget) : null,
        revisedOvers: m.revisedOvers != null ? Number(m.revisedOvers) : null,
      },
      pendingBowlerSelection,
      bowlerOptions,
      strikers,
      currentBowler,
      thisOver,
      runWorm,
      wormSparkline,
      commentary,
      actions,
    };
  }

    return { buildLiveMatchdayViewModel, model: buildLiveMatchdayViewModel, VALID_SPEEDS };
  }
  return { createMatchdayViewModel };
});
