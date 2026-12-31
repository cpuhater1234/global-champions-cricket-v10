/* v10.51 Finals adapter: only the live career is readable/dispatchable.
   A supplied state that is not the live state returns a typed error;
   a dispatch context must reference the live state, GCC and GCC8 (and
   live GCCScorecards when supplied). No non-live bundle is evaluated. */
(() => {
  const empty = { status: 'empty', errorMessage: null };

  function isLiveContext(context) {
    if (context === null || typeof context !== 'object' ||
        Array.isArray(context)) return false;
    if (context.state !== window.GCC?.state) return false;
    if (context.GCC !== window.GCC) return false;
    if (context.GCC8 !== window.GCC8) return false;
    if (context.GCCScorecards !== undefined &&
        context.GCCScorecards !== window.GCCScorecards) return false;
    return true;
  }

  function getViewModel(suppliedState) {
    if (suppliedState !== undefined && suppliedState !== window.GCC?.state) {
      return {
        status: 'error',
        errorCode: 'NON_LIVE_STATE',
        errorMessage: 'Finals can only be viewed from the live career state.',
      };
    }
    const s = window.GCC?.state, f = s?.finals;
    if (!f) return empty;
    const { stage, top, semis, gfPair, gf } = f;
    const own = s.userClub.abbr;
    const seed = (id) => top.findIndex((c) => c.abbr === id) + 1 || null;
    const userSeed = seed(own);
    const clubsMap = Object.fromEntries(top.map((c) =>
      [c.abbr, { name: c.name, abbreviation: c.abbr }]));
    const finalist = semis.some((r) => r.winner.abbr === own);
    const canEditXI = !!userSeed &&
      (stage === 'ready' || stage === 'gf-ready' && finalist);
    const xiProblem = canEditXI ? window.GCC8.read.xiProblem() || null : null;
    const championClubId = gf?.winner.abbr ?? null;
    const userOutcome = !userSeed ? 'non_qualifier'
      : stage === 'ready' ? 'active'
      : !finalist ? 'eliminated_sf'
      : !gf ? 'active'
      : championClubId === own ? 'champion' : 'runner_up';
    const entries = window.GCCScorecards.entries(s);
    function match(key, h, a, r) {
      const id = entries.find((e) => e.r === r)?.matchId;
      const scores = r ? window.GCC8.designResultCardData(r).sides : null;
      return {
        stage: key === 'gf' ? 'final' : 'semiFinal',
        matchId: id || [s.year, key, h.abbr, a.abbr].join('/'),
        homeClubId: h.abbr,
        awayClubId: a.abbr,
        winnerClubId: r?.winner.abbr ?? null,
        homeSeed: seed(h.abbr),
        awaySeed: seed(a.abbr),
        venue: h.ground ?? null,
        homeScore: scores?.find((c) => c.abbr === h.abbr)?.score ?? null,
        awayScore: scores?.find((c) => c.abbr === a.abbr)?.score ?? null,
        marginText: r?.marginText ?? null,
        scorecardAvailable: !!id,
      };
    }
    const bracket = [
      match('sf1', top[0], top[3], semis[0]),
      match('sf2', top[1], top[2], semis[1]),
    ];
    if (gfPair) bracket.push(match('gf', gfPair.home, gfPair.away, gf));
    const primaryAction = xiProblem
      ? { label: 'Edit Playing XI', action: { type: 'EDIT_FINALS_XI' } }
      : stage === 'semis'
        ? { label: 'Advance to Grand Final', action: { type: 'ADVANCE_FINALS' } }
        : stage === 'done'
          ? { label: 'Season Review', action: { type: 'OPEN_SEASON_REVIEW' } }
          : {
            label: (canEditXI ? 'Play ' : 'Watch ') +
              (stage === 'ready' ? 'Semi-Finals' : 'Grand Final'),
            action: { type: 'PLAY_FINALS', stage },
          };
    return {
      status: 'ready',
      errorMessage: null,
      year: s.year,
      stage,
      qualified: !!userSeed,
      userSeed,
      userOutcome,
      championClubId,
      xiProblem,
      canEditXI,
      primaryAction,
      clubsMap,
      bracket,
      roadToFinal: semis.map((r) => ({
        clubId: r.winner.abbr,
        text: r.winner.name + ' won their semi-final ' + r.marginText,
      })),
    };
  }

  function dispatch(a, context) {
    if (context !== undefined && !isLiveContext(context)) {
      return {
        ok: false,
        error: 'Finals dispatch requires the live state, GCC and GCC8.',
      };
    }
    const m = getViewModel();
    const bad = { ok: false, error: 'Action unavailable for this finals stage.' };
    if (m.status !== 'ready' || window.GCC8.ui.view !== 'finals' ||
        window.GCC8.ui.modal || !a) return bad;
    if (a.type === 'OPEN_SCORECARD') {
      return m.bracket.some((r) =>
        r.matchId === a.matchId && r.scorecardAvailable)
        ? window.GCCScorecards.dispatch(a)
        : bad;
    }
    if (a.type === 'EDIT_FINALS_XI' ? !m.canEditXI
      : a.type !== m.primaryAction.action.type) return bad;
    if (a.type === 'PLAY_FINALS' && a.stage !== m.stage) return bad;
    const command = {
      PLAY_FINALS: 'simulateFinals',
      ADVANCE_FINALS: 'advanceFinals',
      EDIT_FINALS_XI: 'editXI',
      OPEN_SEASON_REVIEW: 'review',
    }[a.type];
    return window.GCC8.dispatch(
      command, command === 'editXI' ? ['finals'] : [])
      ? { ok: true } : bad;
  }

  window.GCCFinals = { getViewModel, dispatch };
})();
