(function () {
  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  function formatStrikeRate(runs, balls, rawSr) {
    if (rawSr != null && rawSr !== '' && Number.isFinite(Number(rawSr))) {
      return Number(rawSr).toFixed(1);
    }
    const b = Number(balls ?? 0);
    if (!Number.isFinite(b) || b <= 0) return null;
    return ((Number(runs ?? 0) * 100) / b).toFixed(1);
  }

  function oversToBalls(oversText) {
    const parts = String(oversText ?? '0.0').split('.');
    const completed = Number(parts[0] || 0);
    const balls = Number(parts[1] || 0);
    return completed * 6 + balls;
  }

  function formatEconomy(runs, oversText, rawEcon) {
    if (rawEcon != null && rawEcon !== '' && Number.isFinite(Number(rawEcon))) {
      return Number(rawEcon).toFixed(2);
    }
    const balls = oversToBalls(oversText);
    if (!Number.isFinite(balls) || balls <= 0) return null;
    return ((Number(runs ?? 0) * 6) / balls).toFixed(2);
  }

  function normalizeMaidens(raw) {
    if (raw == null || raw === '') return null;
    const n = Number(raw);
    return Number.isFinite(n) ? n : null;
  }

  function normalizePotm(raw) {
    if (!raw) return null;
    if (typeof raw === 'string') {
      return { name: raw };
    }
    const name = String(raw.name ?? raw.playerName ?? '').trim();
    if (!name) return null;
    return {
      name,
      ...(raw.reason ? { reason: String(raw.reason) } : {}),
      ...(raw.playerId != null || raw.id != null ? { playerId: Number(raw.playerId ?? raw.id) } : {}),
    };
  }

  function normalizeInnings(raw, idx) {
    const batting = (Array.isArray(raw.batting) ? raw.batting : []).map((b) => {
      const runs = Number(b.runs ?? 0);
      const balls = Number(b.balls ?? 0);
      return {
        ...(b.playerId != null || b.id != null ? { playerId: Number(b.playerId ?? b.id) } : {}),
        name: String(b.name ?? ''),
        dismissal: String(b.dismissal ?? b.howOut ?? 'not out'),
        runs,
        balls,
        fours: Number(b.fours ?? 0),
        sixes: Number(b.sixes ?? 0),
        strikeRate: formatStrikeRate(runs, balls, b.strikeRate ?? b.sr),
      };
    });

    const bowling = (Array.isArray(raw.bowling) ? raw.bowling : []).map((bw) => {
      const runs = Number(bw.runs ?? 0);
      const overs = String(bw.overs ?? '0.0');
      return {
        ...(bw.playerId != null || bw.id != null ? { playerId: Number(bw.playerId ?? bw.id) } : {}),
        name: String(bw.name ?? ''),
        overs,
        maidens: normalizeMaidens(bw.maidens),
        runs,
        wickets: Number(bw.wickets ?? 0),
        economy: formatEconomy(runs, overs, bw.economy ?? bw.econ),
      };
    });

    const fallOfWickets = (Array.isArray(raw.fallOfWickets ?? raw.fow) ? (raw.fallOfWickets ?? raw.fow) : []).map((f, fIdx) => ({
      wicket: Number(f.wicket ?? fIdx + 1),
      score: Number(f.score ?? f.runs ?? 0),
      overs: String(f.overs ?? f.over ?? '0.0'),
      ...(f.batterName || f.name ? { batterName: String(f.batterName ?? f.name) } : {}),
    }));

    return {
      inningsNumber: Number(raw.inningsNumber ?? idx + 1),
      teamName: String(raw.teamName ?? raw.name ?? `Innings ${idx + 1}`),
      shortName: String(raw.shortName ?? raw.abbr ?? ''),
      totalRuns: Number(raw.totalRuns ?? raw.runs ?? 0),
      wickets: Number(raw.wickets ?? 0),
      oversText: String(raw.oversText ?? raw.overs ?? '20.0'),
      runRate: String(raw.runRate ?? raw.crr ?? '0.00'),
      extrasText: String(raw.extrasText ?? raw.extras ?? '0'),
      batting,
      bowling,
      fallOfWickets,
    };
  }

  function normalizeSuperOverInnings(raw) {
    return {
      teamName: String(raw?.teamName ?? raw?.name ?? ''),
      shortName: String(raw?.shortName ?? raw?.abbr ?? ''),
      bowlerName: String(raw?.bowlerName ?? ''),
      ...(raw?.bowlerId != null ? { bowlerId: Number(raw.bowlerId) } : {}),
      deliveries: (Array.isArray(raw?.deliveries) ? raw.deliveries : []).map((d, idx) => ({
        ballLabel: String(d.ballLabel ?? `0.${idx + 1}`),
        outcome: String(d.outcome ?? d.label ?? d.runs ?? '0'),
        runs: Number(d.runs ?? 0),
        isWicket: Boolean(d.isWicket || d.outcome === 'W' || d.label === 'W'),
      })),
      totalText: String(raw?.totalText ?? raw?.total ?? '0/0'),
    };
  }

  function buildFullScorecardViewModel(overrideState) {
    const state = getState(overrideState);
    const sc = state.fullScorecard || state.activeScorecard || state.scorecard || {};
    const innings = (Array.isArray(sc.innings) ? sc.innings : []).map(normalizeInnings);
    const validInningsNums = innings.map((i) => i.inningsNumber);
    const requestedInnings = Number(sc.activeInningsNumber ?? validInningsNums[0] ?? 1);
    const activeInningsNumber = validInningsNums.includes(requestedInnings)
      ? requestedInnings
      : (validInningsNums[0] ?? 1);

    const displayOnly = Boolean(sc.displayOnly);
    const summaryOnly = Boolean(sc.summaryOnly);
    const legacyNotice = displayOnly || summaryOnly
      ? String(sc.legacyNotice ?? 'Display only — archived match not counted in official season stats.')
      : null;

    const potm = normalizePotm(sc.potm);
    const rawSo = Array.isArray(sc.superOverRounds ?? sc.superOver) ? (sc.superOverRounds ?? sc.superOver) : [];
    const superOverRounds = rawSo.map((r, idx) => ({
      roundNumber: Number(r.roundNumber ?? idx + 1),
      firstInnings: normalizeSuperOverInnings(r.firstInnings),
      secondInnings: normalizeSuperOverInnings(r.secondInnings),
      outcomeText: String(r.outcomeText ?? r.summary ?? ''),
    }));

    const actions = innings
      .map((i) => ({ type: 'SELECT_INNINGS', inningsNumber: i.inningsNumber }))
      .concat([{ type: 'CLOSE_SCORECARD' }]);

    const dossierIds = new Set();
    if (potm?.playerId > 0) dossierIds.add(potm.playerId);
    innings.forEach((inn) => {
      inn.batting.forEach((b) => { if (b.playerId > 0) dossierIds.add(b.playerId); });
      inn.bowling.forEach((bw) => { if (bw.playerId > 0) dossierIds.add(bw.playerId); });
    });
    superOverRounds.forEach((r) => {
      if (r.firstInnings.bowlerId > 0) dossierIds.add(r.firstInnings.bowlerId);
      if (r.secondInnings.bowlerId > 0) dossierIds.add(r.secondInnings.bowlerId);
    });
    dossierIds.forEach((playerId) => actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId }));

    return {
      matchId: String(sc.matchId ?? 'scorecard'),
      title: String(sc.title ?? 'Full Scorecard'),
      subtitle: String(sc.subtitle ?? ''),
      venue: String(sc.venue ?? ''),
      resultHeadline: String(sc.resultHeadline ?? ''),
      displayOnly,
      summaryOnly,
      legacyNotice,
      potm,
      activeInningsNumber,
      innings,
      superOverRounds,
      actions,
    };
  }

  function dispatchFullScorecardAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Full Scorecard action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildFullScorecardViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'SELECT_INNINGS') return a.inningsNumber === action.inningsNumber;
      if (action.type === 'OPEN_PLAYER_DOSSIER') return a.playerId === action.playerId;
      return true;
    });

    if (!allowed) {
      throw new Error(`Illegal Full Scorecard action ${action.type}`);
    }

    if (typeof engineOverride?.applyFullScorecardAction === 'function') {
      engineOverride.applyFullScorecardAction(action);
      return { ok: true };
    }

    state.fullScorecard = state.fullScorecard || {};
    switch (action.type) {
      case 'SELECT_INNINGS':
        state.fullScorecard.activeInningsNumber = action.inningsNumber;
        break;
      case 'CLOSE_SCORECARD':
        if (typeof G?.closeScorecard === 'function') G.closeScorecard();
        else if (X?.dispatch) X.dispatch('closeModal');
        break;
      case 'OPEN_PLAYER_DOSSIER':
        if (X?.dispatch) X.dispatch('player', [action.playerId]);
        break;
      default:
        return { ok: false, error: `Unhandled Full Scorecard action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    // Preserve existing window.GCCScorecards bridge (open, entries, resolve, archive, dispatch).
    window.GCCFullScorecardAdapter = {
      buildFullScorecardViewModel,
      dispatchFullScorecardAction,
      model: buildFullScorecardViewModel,
      dispatch: dispatchFullScorecardAction,
    };
  }
})();
