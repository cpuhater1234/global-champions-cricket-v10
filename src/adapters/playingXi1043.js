(function () {
  // v10.33 engine ownership: eligibility thresholds are read from the engine
  // (GCC_RATINGS.xiRules + GCC8.read.xiProblem/profile/emergencyKeeper).
  // Adapters do not invent keeper/bowling/out-of-role cutoffs. When no engine
  // read is available (standalone synthetic model), advisories that need a
  // threshold are omitted rather than guessed; structural XI size is the
  // only presentation count retained.
  const XI_LIMIT = 11;
  function xiRules(R) {
    try { return R?.xiRules?.() || null; } catch { return null; }
  }

  function getEnv() {
    if (typeof window === 'undefined') return {};
    return { G: window.GCC, X: window.GCC8, R: window.GCC_RATINGS, read: window.GCC8_ENGINE_READ };
  }

  function getState(overrideState) {
    if (overrideState) return overrideState;
    if (typeof window !== 'undefined' && window.GCC?.state) return window.GCC.state;
    return {};
  }

  function num(value, fallback = 0) {
    const n = Number(value);
    return Number.isFinite(n) ? n : fallback;
  }

  function playerId(p) {
    return Number(p?.id ?? p?.playerId);
  }

  function normalizeRole(raw) {
    const r = String(raw || 'BAT').toUpperCase();
    if (r === 'WK' || r === 'KEEPER' || r === 'WK-BAT' || r === 'WK_BAT' || r === 'WICKETKEEPER') return 'WK';
    if (r === 'AR' || r === 'ALL' || r === 'ALLROUNDER' || r === 'ALL-ROUNDER') return 'AR';
    if (r === 'BOWL' || r === 'BWL' || r === 'BOWLER') return 'BOWL';
    return 'BAT';
  }

  function resolveUserClub(state) {
    return window.GCCClubResolver?.userClub(state) || state.userClub || null;
  }

  function indexPool(pool) {
    const byId = new Map();
    if (Array.isArray(pool)) {
      for (const p of pool) byId.set(String(p.id ?? p.playerId), p);
    } else if (pool && typeof pool === 'object') {
      for (const [k, p] of Object.entries(pool)) byId.set(String(k), p);
    }
    return byId;
  }

  function resolveRoster(state) {
    const club = resolveUserClub(state);
    const abbr = club?.abbr ?? state.userClub?.abbr;
    const teamIds = abbr && state.teams ? state.teams[abbr] : null;
    if (Array.isArray(teamIds)) {
      const byId = indexPool(state.pool || state.players || state.playerMap || state.allPlayers || []);
      return teamIds.map((id) => (typeof id === 'object' ? id : byId.get(String(id)) || { id })).filter(Boolean);
    }
    if (Array.isArray(state.userRoster)) return state.userRoster;
    if (club && Array.isArray(club.roster)) return club.roster;
    return [];
  }

  function resolveSelectedIds(state, roster) {
    const raw = state.battingOrder ?? state.xi ?? state.playingXIIds ?? state.xiIds ?? state.teamRoom?.xiIds;
    if (Array.isArray(raw)) return raw.map(Number);
    const marked = roster.filter((p) => p.inXI || p.selected);
    return marked.map((p) => Number(p.id ?? p.playerId));
  }

  function injuryRecord(state, p) {
    const id = playerId(p);
    const fromDynasty = state?.dynasty?.injuries?.[id];
    const fromState = state?.injuries?.[id];
    const rec = fromDynasty ?? fromState;
    return rec && typeof rec === 'object' ? rec : null;
  }

  function injuryState(state, p) {
    const rec = injuryRecord(state, p);
    const direct = String(p?.injuryStatus || '').toUpperCase();
    if (direct === 'OUT' || p?.injuredOut || p?.outInjured || (p?.injured && p?.injurySeverity !== 'minor')) return 'OUT';
    if (rec && String(rec.status || '').toUpperCase() === 'OUT') return 'OUT';
    if (rec && String(rec.status || '').toUpperCase() === 'MANAGING') return 'MANAGING';
    if (direct === 'MANAGING') return 'MANAGING';
    return 'FIT';
  }

  function isPlayerOut(state, p) {
    return injuryState(state, p) === 'OUT';
  }

  function injuryLabel(state, p) {
    const rec = injuryRecord(state, p);
    if (p?.injuryLabel) return String(p.injuryLabel);
    if (!rec) return null;
    const parts = [];
    if (rec.type) parts.push(String(rec.type));
    if (rec.roundsLeft != null) parts.push(`${num(rec.roundsLeft)} round${num(rec.roundsLeft) === 1 ? '' : 's'}`);
    return parts.length ? parts.join(' · ') : null;
  }

  function isKeeper(state, p, R) {
    if (R && typeof R.isKeeper === 'function') {
      try { return !!R.isKeeper(p); } catch { /* fall through */ }
    }
    return null; // engine keeper read unavailable: unknown, not a negative
  }

  function ratings(X, value) {
    if (value == null) return null;
    const v = Math.round(num(value));
    if (!X || typeof X.ratingBand !== 'function') return { value: v, band: null, tone: null };
    return { value: v, band: X.ratingBand(v), tone: typeof X.ratingTone === 'function' ? X.ratingTone(v) : null };
  }

  function formTone(value) {
    if (value == null) return 'neutral';
    if (value >= 2) return 'positive';
    if (value <= -1) return 'negative';
    return 'neutral';
  }

  function toPlayerRow(state, p, opts = {}) {
    const id = playerId(p);
    const X = opts.X;
    const R = opts.R;
    const out = isPlayerOut(state, p);
    const injury = injuryState(state, p);
    const ovr = num(p.ovr ?? p.overall);
    const role = normalizeRole(p.role);
    const keeper = isKeeper(state, p, R);
    const formValue = p.form == null ? null : Number(p.form);
    const formLabel = X && typeof X.form === 'function' ? X.form(p) : (p.formLabel ?? null);
    const roleLine = X && typeof X.roleLine === 'function' ? X.roleLine(p) : (p.roleLabel ?? null);
    const roleRaw = String(p.role ?? role);
    const status = Array.isArray(opts.status)
      ? opts.status
      : (X && typeof X.managementTagData === 'function' ? X.managementTagData(p, true) : (out ? [{ text: 'OUT', tone: 'alert' }] : []));
    const label = injuryLabel(state, p);
    return {
      playerId: id,
      name: String(p.name ?? ''),
      role,
      roleRaw,
      roleLabel: roleLine || roleRaw || role,
      ovr,
      overall: ovr,
      ...(p.battingScore != null || p.batting != null || p.bat != null ? { battingScore: num(p.battingScore ?? p.batting ?? p.bat) } : {}),
      ...(p.bowlingScore != null || p.bowling != null || p.bowl != null ? { bowlingScore: num(p.bowlingScore ?? p.bowling ?? p.bowl) } : {}),
      ...(p.keeping != null ? { keeping: num(p.keeping) } : {}),
      injured: out,
      injuryStatus: out ? 'OUT' : 'FIT',
      injuryState: injury,
      ...(label ? { injuryLabel: label } : {}),
      ...(opts.battingOrder != null ? { battingOrder: opts.battingOrder } : {}),
      canPick: Boolean(opts.canPick),
      canSwap: Boolean(opts.canSwap),
      isPendingSwapIn: Boolean(opts.isPendingSwapIn),
      isSwapOutTarget: Boolean(opts.isSwapOutTarget),
      age: p.age != null ? num(p.age) : (state.year && p.birthYear != null ? num(state.year) - num(p.birthYear) : null),
      bat: p.bat != null ? num(p.bat) : (p.battingScore != null ? num(p.battingScore) : (p.batting != null ? num(p.batting) : null)),
      bowl: p.bowl != null ? num(p.bowl) : (p.bowlingScore != null ? num(p.bowlingScore) : (p.bowling != null ? num(p.bowling) : null)),
      fielding: p.fielding != null ? num(p.fielding) : null,
      form: formValue,
      formLabel: formLabel == null ? null : String(formLabel),
      formTone: formTone(formValue),
      status: status.map((tag) => ({ text: String(tag?.text ?? ''), ...(tag?.tone ? { tone: String(tag.tone) } : {}) })).filter((tag) => tag.text),
      slot: p.preferredSlot == null ? null : num(p.preferredSlot),
      keeper,
      outOfRole: Boolean(opts.outOfRole),
      rating: ratings(X, ovr),
      coverAvailable: Boolean(opts.coverAvailable),
      meta: [roleRaw, roleLine, `OVR ${ovr}`].filter(Boolean).join(' · '),
    };
  }

  function resolveContext(state, xiRaw) {
    const hasOutInXI = xiRaw.some((p) => isPlayerOut(state, p));
    if (state.teamRoom?.context === 'injury-replacement' || (hasOutInXI && state.schedule?.length > 0)) {
      return 'injury-replacement';
    }
    if (state.teamRoom?.context === 'mid-season' || (Array.isArray(state.schedule) && state.schedule.length > 0)) {
      return 'mid-season';
    }
    return 'pre-season';
  }

  function teamReturn(state, X) {
    return state.teamReturn ?? state.ui?.teamReturn ?? X?.ui?.teamReturn ?? null;
  }

  function resolveReturnRoute(state, context, X) {
    const ret = teamReturn(state, X);
    if (ret === '@09' || ret === 'finals') return '@09';
    if (state.finals?.stage && state.finals.stage !== 'done') return '@09';
    if (context === 'injury-replacement' && state.finals?.stage) return '@09';
    return '@06';
  }

  function buildNextFixture(state) {
    const f = state.nextFixture || (Array.isArray(state.schedule) ? state.schedule.find((fx) => !fx.played) : null);
    if (!f) return null;
    const ownAbbr = window.GCCClubResolver?.userClub(state)?.abbr || state.userClub?.abbr;
    const home = f.home;
    const away = f.away;
    let homeAway = f.homeAway === 'AWAY' || f.isAway ? 'AWAY' : 'HOME';
    let opponentName = f.opponentName ?? f.opponent?.name;
    let opponentShortName = f.opponentShortName ?? f.opponent?.shortName ?? f.opponent?.abbr;
    let ground = f.ground ?? f.venue;
    let pitchTrait = f.pitchTrait ?? f.pitch;
    if (home && away) {
      const homeAbbr = window.GCCClubResolver?.resolveClub(state, home)?.abbr ?? home.abbr;
      const ownIsHome = ownAbbr ? homeAbbr === ownAbbr : true;
      homeAway = ownIsHome ? 'HOME' : 'AWAY';
      const opponent = ownIsHome ? away : home;
      opponentName = opponentName ?? window.GCCClubResolver?.resolveClub(state, opponent)?.name ?? opponent?.name;
      opponentShortName = opponentShortName ?? window.GCCClubResolver?.resolveClub(state, opponent)?.abbr ?? opponent?.abbr;
      ground = ground ?? home.ground;
      pitchTrait = pitchTrait ?? home.trait;
    }
    return {
      round: num(f.round, 1),
      homeAway,
      opponentName: String(opponentName ?? ''),
      opponentShortName: String(opponentShortName ?? ''),
      ground: String(ground ?? ''),
      pitchTrait: String(pitchTrait ?? 'Balanced'),
      weather: String(f.weather ?? 'Clear'),
      ...(f.groundReport ? { groundReport: String(f.groundReport) } : {}),
    };
  }

  function conditionsText(conditions) {
    if (!conditions) return null;
    if (typeof conditions === 'string') return conditions;
    if (conditions.text) return String(conditions.text);
    const parts = [];
    if (conditions.pace != null) parts.push(`pace ${conditions.pace > 0 ? '+' : ''}${conditions.pace}`);
    if (conditions.spin != null) parts.push(`spin ${conditions.spin > 0 ? '+' : ''}${conditions.spin}`);
    if (conditions.boundary != null) parts.push(`boundary ${conditions.boundary > 0 ? '+' : ''}${conditions.boundary}`);
    return parts.length ? parts.join(' · ') : null;
  }


  // Season progress as the game records it: round 0-14, then finals (null until
  // drawn, then ready | semis | gf-ready | done). Fixtures carry no "played" flag.
  function seasonProgress(state) {
    const started = Array.isArray(state.fullSchedule) && state.fullSchedule.length > 0;
    if (state.dynasty?.offseason) return 'offseason';
    if (state.finals?.stage === 'done') return 'complete';
    if (state.finals?.stage) return 'finals';
    if (!started) return 'preseason';
    return Number(state.round) >= 14 ? 'finals-pending' : 'league';
  }

  function buildPlayingXIViewModel(overrideState) {
    const state = getState(overrideState);
    const { X, R } = getEnv();
    const roster = resolveRoster(state);
    const byId = new Map(roster.map((p) => [playerId(p), p]));
    const selectedIds = resolveSelectedIds(state, roster).filter((id) => byId.has(id));
    const selectedSet = new Set(selectedIds);
    const xiRaw = selectedIds.map((id) => byId.get(id));
    const benchRaw = roster.filter((p) => !selectedSet.has(playerId(p)));

    const context = resolveContext(state, xiRaw);
    const returnRoute = resolveReturnRoute(state, context, X);
    const pendingRaw = state.pendingSwapIn ?? state.teamRoom?.pendingSwapInId;
    const pendingSwapInId = pendingRaw != null ? Number(pendingRaw) : null;
    const validPendingIn = pendingSwapInId != null && !selectedSet.has(pendingSwapInId) && byId.has(pendingSwapInId)
      ? byId.get(pendingSwapInId)
      : null;

    const selectedCount = xiRaw.length;
    const injuredOutInXI = xiRaw.filter((p) => isPlayerOut(state, p)).length;
    const coverFor = (p) => {
      try { return Boolean(X?.read?.coverStatus?.(playerId(p))?.canSign); } catch { return false; }
    };

    const xi = xiRaw.map((p, idx) =>
      toPlayerRow(state, p, {
        X,
        R,
        battingOrder: idx + 1,
        canPick: false,
        canSwap: false,
        isPendingSwapIn: false,
        isSwapOutTarget: Boolean(validPendingIn),
        coverAvailable: coverFor(p),
        outOfRole: (() => {
          try { const below = xiRules(R)?.outOfRoleFitBelow; return Boolean(below != null && R?.battingPositionFit && R.battingPositionFit(p, idx + 1) < below); } catch { return false; }
        })(),
      })
    );

    const bench = benchRaw.map((p) => {
      const out = isPlayerOut(state, p);
      return toPlayerRow(state, p, {
        X,
        R,
        canPick: !out && selectedCount < XI_LIMIT && !validPendingIn,
        canSwap: !out && selectedCount >= XI_LIMIT && !validPendingIn,
        isPendingSwapIn: Boolean(validPendingIn && playerId(validPendingIn) === playerId(p)),
        isSwapOutTarget: false,
        coverAvailable: coverFor(p),
      });
    });

    const pendingSwapIn = validPendingIn
      ? toPlayerRow(state, validPendingIn, { X, R, isPendingSwapIn: true, coverAvailable: coverFor(validPendingIn) })
      : null;

    const keeperOf = (p) => isKeeper(state, p, R);
    // Engine picks the eligible keeper with the highest keeping rating;
    // stable sort keeps batting order as the tiebreak.
    const keeperReads = xiRaw.map(keeperOf);
    const xiKeeper = xiRaw.filter((p, i) => keeperReads[i] === true).sort((a, b) => num(b.keeping) - num(a.keeping))[0] || null;
    // null = keeper read unavailable (unknown); only a definite engine
    // negative (all reads false, or an emergency keeper) is "no keeper".
    const keeperUnknown = !xiKeeper && keeperReads.some((v) => v == null);
    const profile = (() => { try { return X?.profile?.() || null; } catch { return null; } })();
    const rules = xiRules(R);
    const bowlingOptions = profile?.bowlingOptions != null ? num(profile.bowlingOptions) : null;
    const oversCapacity = profile?.oversCapacity != null ? num(profile.oversCapacity) : null;
    const emergency = (() => { try { return X?.read?.emergencyKeeper?.() || null; } catch { return null; } })();
    const recognisedKeeper = xiKeeper ? true : (keeperUnknown && !emergency ? null : false);
    const problem = (() => { try { return String(X?.read?.xiProblem?.() || ''); } catch { return ''; } })();
    const resolvedKeeperId = xiKeeper
      ? playerId(xiKeeper)
      : (emergency && emergency.id != null ? Number(emergency.id) : null);
    if (resolvedKeeperId != null) {
      for (const row of xi) {
        if (row.playerId === resolvedKeeperId) row.isResolvedKeeper = true;
      }
    }

    // One keeper advisory, here. The hub brief still surfaces the
    // engine xiAdvisory; the XI rail must not repeat it, and the
    // Next match callout below no longer restates it either.
    const advisoryWarnings = [];
    if (selectedCount > 0 && recognisedKeeper === false) {
      advisoryWarnings.push(emergency
        ? `No specialist wicketkeeper. ${emergency.name} keeps (keeping ${emergency.keeping}). The match can proceed.`
        : 'No recognised wicketkeeper in XI.');
    }
    if (selectedCount > 0 && bowlingOptions != null && rules?.minBowlingOptions != null && bowlingOptions < rules.minBowlingOptions) {
      advisoryWarnings.push(`Only ${bowlingOptions} bowling options selected (${rules.minBowlingOptions} recommended).`);
    }

    const avg = (arr) => (arr.length ? Math.round(arr.reduce((a, b) => a + b, 0) / arr.length) : 0);
    const profileRating = profile?.overall != null ? Math.round(num(profile.overall)) : null;
    const xiRating = selectedCount === XI_LIMIT && profileRating != null
      ? profileRating
      : avg(xiRaw.map((p) => num(p.ovr ?? p.overall)));
    const battingScore = profile?.battingResources != null
      ? num(profile.battingResources)
      : avg(xiRaw.map((p) => num(p.bat ?? p.battingScore ?? p.batting ?? p.ovr ?? p.overall)));
    const bowlingScore = profile?.bowlingResources != null
      ? num(profile.bowlingResources)
      : avg(xiRaw.map((p) => num(p.bowl ?? p.bowlingScore ?? p.bowling ?? p.ovr ?? p.overall)));
    const nextFixture = buildNextFixture(state);
    const club = resolveUserClub(state) || {};
    const ground = (() => {
      try {
        const g = X?.managementGroundData?.();
        if (g && g.name) return { name: String(g.name), description: String(g.description || '') };
      } catch { /* fall through */ }
      return {
        name: String(club.ground ?? nextFixture?.ground ?? 'Home ground'),
        description: String(club.trait ?? nextFixture?.pitchTrait ?? 'Balanced surface'),
      };
    })();
    const conditions = (() => { try { return X?.managementConditions?.() || null; } catch { return null; } })();

    const blockingReasons = [];
    if (selectedCount < XI_LIMIT) {
      blockingReasons.push(`Select ${XI_LIMIT - selectedCount} More`);
    } else if (selectedCount > XI_LIMIT) {
      blockingReasons.push(`Remove ${selectedCount - XI_LIMIT} Player${selectedCount - XI_LIMIT === 1 ? '' : 's'}`);
    }
    if (injuredOutInXI > 0) {
      blockingReasons.push(`${injuredOutInXI} injured OUT player${injuredOutInXI === 1 ? '' : 's'} must be replaced.`);
    }
    if (validPendingIn) blockingReasons.push('Finish the swap before lodging the XI.');
    if (problem && !blockingReasons.some((reason) => reason === problem)) blockingReasons.push(problem);

    const canConfirm = selectedCount === XI_LIMIT && injuredOutInXI === 0 && !validPendingIn && !problem;
    const fullSchedule = Array.isArray(state.fullSchedule) ? state.fullSchedule : [];
    const progress = seasonProgress(state);
    const seasonStarted = fullSchedule.length > 0;
    const returnLabel = returnRoute === '@09'
      ? 'Return to finals'
      : progress === 'league'
        ? 'Return to matchday'
        : progress === 'preseason' ? 'Lodge XI & Start Season' : 'Return to season';
    let confirmLabel = 'Confirm XI';
    if (selectedCount < XI_LIMIT) {
      confirmLabel = `Select ${XI_LIMIT - selectedCount} More`;
    } else if (injuredOutInXI > 0) {
      confirmLabel = 'Replace Injured OUT Player';
    } else if (validPendingIn) {
      confirmLabel = 'Finish Swap';
    } else if (problem) {
      confirmLabel = 'Resolve Selection Issue';
    } else if (seasonStarted) {
      confirmLabel = returnLabel;
    } else if (context === 'injury-replacement') {
      confirmLabel = 'Confirm Injury Replacement';
    } else {
      confirmLabel = 'Lodge XI & Start Season';
    }
    const seasonLabel = {
      offseason: 'Offseason',
      complete: 'Season complete',
      finals: 'Finals',
      'finals-pending': 'Regular season complete',
      league: `Round ${Number(state.round) + 1}`,
      preseason: num(state.year, 2008) === 2008 ? 'Foundation' : 'Preseason',
    }[progress];

    const actions = [];
    const push = (action) => actions.push(action);
    push({ type: 'OPEN_TEAM_ANALYSIS' });
    push({ type: 'SELECT_RECOMMENDED_XI' });
    push({ type: 'RESET_NATURAL_ORDER' });
    push({ type: 'CLEAR_XI' });

    roster.forEach((p) => {
      push({ type: 'OPEN_PLAYER_DOSSIER', playerId: playerId(p) });
    });

    if (validPendingIn) {
      push({ type: 'CANCEL_SWAP' });
      const inId = playerId(validPendingIn);
      xi.forEach((row) => {
        push({ type: 'REPLACE_XI', outPlayerId: row.playerId, inPlayerId: inId });
      });
    } else {
      bench.forEach((row) => {
        if (row.canPick) push({ type: 'ADD_TO_XI', playerId: row.playerId });
        if (row.canSwap) push({ type: 'BEGIN_SWAP', playerId: row.playerId });
        if (row.coverAvailable) push({ type: 'OPEN_INJURY_COVER', playerId: row.playerId });
      });
      xi.forEach((row, idx) => {
        push({ type: 'REMOVE_FROM_XI', playerId: row.playerId });
        if (idx > 0) push({ type: 'MOVE_BATTING_SLOT', playerId: row.playerId, direction: 'up' });
        if (idx < xi.length - 1) push({ type: 'MOVE_BATTING_SLOT', playerId: row.playerId, direction: 'down' });
        if (row.coverAvailable) push({ type: 'OPEN_INJURY_COVER', playerId: row.playerId });
      });
    }

    if (canConfirm) push({ type: 'CONFIRM_PLAYING_XI' });

    const balanceTone = problem
      ? 'blocker'
      : (recognisedKeeper === false || (bowlingOptions != null && rules?.minBowlingOptions != null && bowlingOptions < rules.minBowlingOptions))
        ? 'advisory'
        : 'ok';
    const balanceText = problem
      ? problem
      : [
          bowlingOptions != null && oversCapacity != null ? `${bowlingOptions} bowling options cover ${oversCapacity} overs.` : '',
          recognisedKeeper ? `${xiKeeper.name} keeps.` : recognisedKeeper == null ? 'Keeper check unavailable.' : emergency ? '' : 'No wicketkeeper in the XI.',
          profile ? `Pace ${profile.paceAttack == null ? '–' : Math.round(profile.paceAttack)} · spin ${profile.spinAttack == null ? '–' : Math.round(profile.spinAttack)} · fielding ${profile.fielding == null ? '–' : Math.round(profile.fielding)}.` : '',
        ].filter(Boolean).join(' ');
    const advisoryTitle = 'Next match';
    const openQuestion = problem
      ? ''
      : (teamReturn(state, X) === 'finals' ? '' : (() => { try { return String(X?.nextCommitment?.() || ''); } catch { return ''; } })());

    return {
      year: num(state.year, 2008),
      context,
      returnRoute,
      returnLabel,
      seasonLabel,
      progress,
      nextFixture,
      club: {
        name: String(club.name ?? ''),
        abbr: String(club.abbr ?? ''),
        ground: ground.name,
        trait: ground.description,
        color: club.color ?? club.c ?? null,
        accent: club.accent ?? club.a ?? null,
        ink: club.ink ?? club.t ?? null,
        presentation: club.presentation ?? { color: club.color ?? club.c ?? null, accent: club.accent ?? club.a ?? null, ink: club.ink ?? club.t ?? null },
      },
      desk: {
        kicker: [state.year, club.name].filter((part) => part != null && part !== '').join(' · '),
        count: selectedCount,
        rating: selectedCount === XI_LIMIT ? ratings(X, xiRating) : null,
        returnLabel,
        problem,
        openQuestion,
        advisoryTitle,
        swapping: Boolean(validPendingIn),
        incomingName: validPendingIn ? String(validPendingIn.name ?? '') : '',
      },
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
        keeperName: xiKeeper?.name ?? emergency?.name ?? null,
        keeperLabel: xiKeeper ? 'WK in XI' : emergency ? `Emergency keeper · keeping ${emergency.keeping}` : recognisedKeeper == null ? 'Keeper check unavailable' : 'No keeper',
        ground,
        conditions: conditionsText(conditions),
        balanceTitle: `${ground.name} Balance Check`,
        balanceText,
        balanceTone,
        paceAttack: profile?.paceAttack ?? null,
        spinAttack: profile?.spinAttack ?? null,
        fielding: profile?.fielding ?? null,
        chemistry: profile?.chemistry ?? null,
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

  function dispatchLive(action, X, G, state) {
    const run = (name, args) => {
      if (typeof X?.dispatch !== 'function') return { ok: false, error: 'The live engine is unavailable.' };
      return X.dispatch(name, Array.isArray(args) ? args : []) ? { ok: true } : { ok: false, error: `The engine declined ${name}.` };
    };
    switch (action.type) {
      case 'OPEN_TEAM_ANALYSIS': return run('teamAnalysis');
      case 'OPEN_PLAYER_DOSSIER': return run('inspect', [action.playerId]);
      case 'OPEN_INJURY_COVER': return run('cover', [action.playerId]);
      case 'SELECT_RECOMMENDED_XI': return run('autoPick');
      case 'RESET_NATURAL_ORDER': return run('naturalOrder');
      case 'CLEAR_XI': return run('clearXI');
      case 'ADD_TO_XI': return run('select', [action.playerId]);
      case 'REMOVE_FROM_XI': return run('remove', [action.playerId]);
      case 'BEGIN_SWAP': return run('swapIn', [action.playerId]);
      case 'CANCEL_SWAP': return run('cancelSwap');
      case 'REPLACE_XI': {
        if (state?.pendingSwapIn === action.inPlayerId || state?.teamRoom?.pendingSwapInId === action.inPlayerId) {
          return run('swapOut', [action.outPlayerId]);
        }
        return run('swapSelectedWith', [action.outPlayerId, action.inPlayerId]);
      }
      case 'MOVE_BATTING_SLOT': return run('move', [action.playerId, action.direction === 'up' ? -1 : 1]);
      case 'CONFIRM_PLAYING_XI': return run('lodge');
      default: return { ok: false, error: `Unhandled Playing XI action: ${action.type}` };
    }
  }

  function dispatchPlayingXIAction(action, engineOverride, mode) {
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

    const live = mode === 'live' || engineOverride?.live === true;
    if (live) return dispatchLive(action, X, G, state);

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
        if (X?.dispatch) X.dispatch('inspect', [action.playerId]);
        break;
      case 'OPEN_INJURY_COVER':
        if (X?.dispatch) X.dispatch('cover', [action.playerId]);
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
