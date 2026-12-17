(function () {
  function getEngine(engineOverride) {
    return engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null) || null;
  }

  function getHost(engineOverride) {
    return engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null) || null;
  }

  function getState(overrideState, engineOverride) {
    if (overrideState) return overrideState;
    if (engineOverride?.state) return engineOverride.state;
    return getEngine(engineOverride)?.state || {};
  }

  function getClubs(state, engineOverride) {
    const G = getEngine(engineOverride);
    if (Array.isArray(G?.CLUBS) && G.CLUBS.length > 0) return G.CLUBS;
    if (Array.isArray(state.clubs) && state.clubs.length > 0) return state.clubs;
    if (Array.isArray(state.teams)) return state.teams;
    return [];
  }

  function toConditionLevel(val) {
    if (val === 'low' || val === 'mid' || val === 'high') return val;
    const n = Number(val ?? 50);
    if (n >= 70) return 'high';
    if (n >= 40) return 'mid';
    return 'low';
  }

  function toConditionBand(label, raw) {
    if (raw && typeof raw === 'object') {
      return {
        label: String(raw.label ?? label),
        level: toConditionLevel(raw.level ?? raw.score ?? raw.value),
        ...(raw.detail ? { detail: String(raw.detail) } : {}),
      };
    }
    return {
      label,
      level: toConditionLevel(raw),
    };
  }

  function hasSavedCareer(state, engineOverride) {
    const G = getEngine(engineOverride);
    if (typeof G?.hasSave === 'function') return Boolean(G.hasSave());
    if (state.saveInfo?.saved != null) return Boolean(state.saveInfo.saved);
    return Boolean(state.userClub && (Number(state.year) > 0 || Number(state.round) > 0));
  }

  function buildTitleViewModel(overrideState, engineOverride) {
    const state = getState(overrideState, engineOverride);
    const saved = hasSavedCareer(state, engineOverride);
    const saveInfo = {
      saved,
      saveKey: String(state.saveInfo?.saveKey ?? 'gcc-save-v10'),
      ...(state.userClub?.name ? { clubName: String(state.userClub.name) } : {}),
      ...(state.userClub?.abbr ? { clubShortName: String(state.userClub.abbr) } : {}),
      ...(state.year != null ? { year: Number(state.year) } : {}),
      ...(state.round != null ? { round: Number(state.round) } : {}),
      ...(state.saveInfo?.updatedAt ? { updatedAt: String(state.saveInfo.updatedAt) } : {}),
    };

    const actions = [];
    if (saved) actions.push({ type: 'CONTINUE_CAREER' });
    actions.push({ type: 'NEW_CAREER' });
    actions.push({ type: 'OPEN_GUIDE' });

    return {
      title: String(state.title ?? 'Global Champions Cricket'),
      subtitle: String(state.subtitle ?? 'Inaugural Season'),
      saveInfo,
      canContinue: saved,
      canStartNew: true,
      storageWarning: state.storageWarning ? String(state.storageWarning) : null,
      actions,
    };
  }

  function buildChooseClubViewModel(overrideState, engineOverride) {
    const state = getState(overrideState, engineOverride);
    const X = getHost(engineOverride);
    const clubsRaw = getClubs(state, engineOverride);
    const revealedList = Array.isArray(state.revealedClubs) ? state.revealedClubs.map(String) : [];
    const revealedSet = new Set(revealedList);

    const clubs = clubsRaw.map((c, idx) => {
      const id = Number(c.id ?? idx + 1);
      const shortName = String(c.abbr ?? c.shortName ?? c.name ?? `C${idx + 1}`).toUpperCase();
      const revealed = revealedSet.size === 0 || revealedSet.has(shortName) || Boolean(c.revealed);
      return {
        id,
        name: String(c.name ?? shortName),
        shortName,
        city: String(c.city ?? c.region ?? ''),
        ground: String(c.ground ?? c.venue ?? ''),
        identityTag: String(c.identityTag ?? c.style ?? 'Balanced'),
        pitchTrait: String(c.pitchTrait ?? c.pitch ?? 'Balanced'),
        difficulty: (c.difficulty === 'easy' || c.difficulty === 'hard') ? c.difficulty : 'medium',
        blurb: String(c.blurb ?? c.summary ?? ''),
        conditionBands: [
          toConditionBand('Batting', c.batting ?? c.bat ?? 60),
          toConditionBand('Bowling', c.bowling ?? c.bowl ?? 60),
          toConditionBand('Conditions', c.conditions ?? c.pace ?? 55),
        ],
        revealed,
      };
    });

    const selectedClub = state.userClub
      ? (clubs.find((c) => c.shortName === String(state.userClub.abbr ?? '').toUpperCase()) || clubs[0] || null)
      : null;

    const revealedCount = clubs.filter((c) => c.revealed).length;
    const totalCount = clubs.length;
    const mode = (X?.ui?.view === 'club' || selectedClub) ? 'select' : 'draw';

    const draw = {
      revealedCount,
      totalCount,
      allRevealed: totalCount > 0 && revealedCount >= totalCount,
      revealedClubIds: clubs.filter((c) => c.revealed).map((c) => c.id),
    };

    const actions = [];
    if (mode === 'draw') {
      if (!draw.allRevealed) {
        actions.push({ type: 'REVEAL_NEXT_CLUB' });
        actions.push({ type: 'REVEAL_ALL_CLUBS' });
      }
      actions.push({ type: 'PROCEED_FROM_DRAW' });
    }
    clubs.forEach((c) => {
      actions.push({ type: 'SELECT_CLUB', clubId: c.id });
    });
    if (selectedClub) {
      actions.push({ type: 'CONFIRM_CLUB', clubId: selectedClub.id });
    }

    return {
      mode,
      draw,
      clubs,
      selectedClubId: selectedClub ? selectedClub.id : null,
      selectedClub,
      actions,
    };
  }

  function buildSigningWindowViewModel(overrideState, engineOverride) {
    const state = getState(overrideState, engineOverride);
    const recruit = state.recruit || state.signingWindow || {};
    const day = Number(recruit.day ?? state.signingDay ?? 1);
    const totalDays = Number(recruit.totalDays ?? 5);
    const started = Boolean(recruit.started ?? day > 0);
    const complete = Boolean(recruit.complete ?? day >= totalDays);
    const rawFilter = recruit.wireFilter ?? 'all';
    const wireFilter = (rawFilter === 'signed' || rawFilter === 'declined') ? rawFilter : 'all';

    const rawWire = Array.isArray(recruit.wire)
      ? recruit.wire
      : Array.isArray(state.log)
        ? state.log.filter((e) => e && (e.type === 'signed' || e.type === 'declined' || e.kind === 'signing'))
        : [];

    const wire = rawWire.map((entry, idx) => ({
      id: String(entry.id ?? `wire-${idx}`),
      day: Number(entry.day ?? day),
      type: entry.type === 'declined' ? 'declined' : 'signed',
      headline: String(entry.headline ?? entry.text ?? ''),
      ...(entry.clubName ? { clubName: String(entry.clubName) } : {}),
      ...(entry.clubShortName ? { clubShortName: String(entry.clubShortName) } : {}),
      ...(entry.playerName ? { playerName: String(entry.playerName) } : {}),
      ...(entry.detail ? { detail: String(entry.detail) } : {}),
    }));

    const filteredWire = wireFilter === 'all' ? wire : wire.filter((w) => w.type === wireFilter);
    const signedCount = wire.filter((w) => w.type === 'signed').length;
    const declinedCount = wire.filter((w) => w.type === 'declined').length;

    const actions = [
      { type: 'SET_WIRE_FILTER', filter: 'all' },
      { type: 'SET_WIRE_FILTER', filter: 'signed' },
      { type: 'SET_WIRE_FILTER', filter: 'declined' },
    ];
    if (!started) actions.push({ type: 'START_WINDOW' });
    if (started && !complete) actions.push({ type: 'ADVANCE_DAY' });
    if (complete) actions.push({ type: 'ENTER_DRAFT_LOTTERY' });

    return {
      day,
      totalDays,
      started,
      complete,
      signedCount,
      declinedCount,
      wireFilter,
      wire,
      filteredWire,
      actions,
    };
  }

  function dispatchTitleAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') return { ok: false, error: 'Invalid title action.' };
    const X = getHost(engineOverride);
    const call = (cmd, args) => {
      if (typeof X?.dispatch === 'function') return X.dispatch(cmd, args);
      throw new Error(`Host dispatch ${cmd} is unavailable`);
    };

    switch (action.type) {
      case 'CONTINUE_CAREER':
        call('continue');
        break;
      case 'NEW_CAREER':
        call('play');
        break;
      case 'OPEN_GUIDE':
        call('guide');
        break;
      default:
        return { ok: false, error: `Unhandled title action: ${action.type}` };
    }
    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  function dispatchChooseClubAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') return { ok: false, error: 'Invalid choose-club action.' };
    const G = getEngine(engineOverride);
    const X = getHost(engineOverride);
    const state = getState(null, engineOverride);
    const vm = buildChooseClubViewModel(state, engineOverride);
    const call = (cmd, args) => {
      if (typeof X?.dispatch === 'function') return X.dispatch(cmd, args);
      throw new Error(`Host dispatch ${cmd} is unavailable`);
    };

    switch (action.type) {
      case 'REVEAL_NEXT_CLUB':
        call('revealClub');
        break;
      case 'REVEAL_ALL_CLUBS': {
        const remaining = vm.clubs.filter((c) => !c.revealed);
        if (remaining.length === 0) call('revealClub');
        else remaining.forEach((c) => call('revealClub', [c.shortName]));
        break;
      }
      case 'PROCEED_FROM_DRAW':
        call('world');
        break;
      case 'SELECT_CLUB': {
        const club = vm.clubs.find((c) => c.id === action.clubId);
        if (!club) return { ok: false, error: `Unknown clubId: ${action.clubId}` };
        call('club', [club.shortName]);
        break;
      }
      case 'CONFIRM_CLUB': {
        const club = vm.clubs.find((c) => c.id === action.clubId);
        if (!club) return { ok: false, error: `Unknown clubId: ${action.clubId}` };
        if (typeof G?.confirmClub === 'function') G.confirmClub(club.shortName);
        else call('confirmClub', [club.shortName]);
        break;
      }
      default:
        return { ok: false, error: `Unhandled choose-club action: ${action.type}` };
    }
    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  function dispatchSigningWindowAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') return { ok: false, error: 'Invalid signing-window action.' };
    const G = getEngine(engineOverride);
    const X = getHost(engineOverride);
    const state = getState(null, engineOverride);
    const call = (cmd, args) => {
      if (typeof X?.dispatch === 'function') return X.dispatch(cmd, args);
      throw new Error(`Host dispatch ${cmd} is unavailable`);
    };

    state.recruit = state.recruit || {};
    switch (action.type) {
      case 'SET_WIRE_FILTER':
        state.recruit.wireFilter = action.filter;
        break;
      case 'START_WINDOW':
        if (typeof G?.startSigningWindow === 'function') G.startSigningWindow();
        else call('recruit');
        break;
      case 'ADVANCE_DAY':
        if (typeof G?.advanceSigningDay === 'function') G.advanceSigningDay();
        else call('recruit', ['next']);
        break;
      case 'ENTER_DRAFT_LOTTERY':
        call('draft');
        break;
      default:
        return { ok: false, error: `Unhandled signing-window action: ${action.type}` };
    }
    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCEarlyScreens = {
      buildTitleViewModel,
      dispatchTitleAction,
      buildChooseClubViewModel,
      dispatchChooseClubAction,
      buildSigningWindowViewModel,
      dispatchSigningWindowAction,
    };
  }
})();
