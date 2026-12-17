(function () {
  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  // --- @01. Title Screen ---
  function buildTitleViewModel(overrideState) {
    const state = getState(overrideState);
    const t = state.titleScreen || {};
    const saved = Boolean(t.saved ?? state.hasSavedCareer ?? false);
    const storageBlocked = Boolean(t.storageBlocked ?? state.storageBlocked ?? false);
    const primaryCta = saved ? 'CONTINUE_CAREER' : 'NEW_CAREER';

    const actions = [{ type: 'NEW_CAREER' }, { type: 'OPEN_GUIDE' }];
    if (saved) actions.unshift({ type: 'CONTINUE_CAREER' });

    return {
      title: String(t.title ?? 'Global Champions Cricket'),
      subtitle: String(t.subtitle ?? 'Inaugural Season'),
      saveInfo: {
        saved,
        saveKey: String(t.saveKey ?? 'gcc-save-v10'),
        clubName: t.clubName != null ? String(t.clubName) : null,
        seasonLabel: t.seasonLabel != null ? String(t.seasonLabel) : null,
        resumeNote: t.resumeNote != null ? String(t.resumeNote) : null,
        storageBlocked,
        hasSilentRecoveryCheckpoint: Boolean(t.hasSilentRecoveryCheckpoint),
      },
      primaryCta,
      continueDisabled: !saved,
      storageWarning: storageBlocked
        ? 'Browser storage is blocked — autosave cannot persist across reloads.'
        : null,
      actions,
    };
  }

  function dispatchTitleAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Title action.' };
    }
    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildTitleViewModel(state);

    if (!vm.actions.some((a) => a.type === action.type)) {
      throw new Error(`Illegal Title action ${action.type}`);
    }

    switch (action.type) {
      case 'CONTINUE_CAREER':
        if (vm.saveInfo.hasSilentRecoveryCheckpoint && typeof G?.recoverSaveSilently === 'function') {
          G.recoverSaveSilently();
        }
        if (typeof G?.continueCareer === 'function') G.continueCareer();
        else if (X?.dispatch) X.dispatch('continue');
        break;
      case 'NEW_CAREER':
        if (vm.saveInfo.saved) {
          state.confirmationsGuides = state.confirmationsGuides || {};
          state.confirmationsGuides.dialogType = 'career-choice';
          if (X?.dispatch) X.dispatch('careerChoice');
        } else if (typeof G?.newCareer === 'function') {
          G.newCareer();
        } else if (X?.dispatch) {
          X.dispatch('newCareer');
        }
        break;
      case 'OPEN_GUIDE':
        state.confirmationsGuides = state.confirmationsGuides || {};
        state.confirmationsGuides.dialogType = 'handbook';
        if (X?.dispatch) X.dispatch('guide');
        break;
      default:
        return { ok: false, error: `Unhandled Title action: ${action.type}` };
    }
    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  // --- @02. Choose Founding Club ---
  function normalizeBand(raw, key, label) {
    const lvl = String(raw?.level ?? 'mid').toLowerCase();
    return {
      key,
      label,
      level: ['low', 'mid', 'high'].includes(lvl) ? lvl : 'mid',
      valueText: String(raw?.valueText ?? raw?.value ?? 'Balanced'),
    };
  }

  function buildChooseClubViewModel(overrideState) {
    const state = getState(overrideState);
    const cc = state.chooseClub || {};
    const clubsRaw = Array.isArray(cc.clubs) ? cc.clubs : [];
    const clubs = clubsRaw.map((c) => ({
      clubId: Number(c.clubId ?? c.id ?? 0),
      clubName: String(c.clubName ?? c.name ?? ''),
      shortName: String(c.shortName ?? c.abbr ?? ''),
      isExpansion: Boolean(c.isExpansion),
      ground: String(c.ground ?? c.homeGround ?? ''),
      traitPill: String(c.traitPill ?? 'Balanced'),
      groundRead: String(c.groundRead ?? ''),
      plan: String(c.plan ?? ''),
      conditionBands: Array.isArray(c.conditionBands) && c.conditionBands.length === 3
        ? c.conditionBands
        : [
            normalizeBand(c.paceCarry, 'pace_carry', 'Pace & carry'),
            normalizeBand(c.spinGrip, 'spin_grip', 'Spin & grip'),
            normalizeBand(c.boundaries, 'boundaries', 'Boundaries'),
          ],
    }));

    const drawRaw = cc.draw || {};
    const totalCount = Number(drawRaw.totalCount ?? (clubs.length || 8));
    const revealedCount = Number(drawRaw.revealedCount ?? totalCount);
    const complete = Boolean(drawRaw.complete ?? revealedCount >= totalCount);
    const draw = {
      active: Boolean(drawRaw.active ?? cc.mode === 'draw'),
      revealedCount,
      totalCount,
      paused: Boolean(drawRaw.paused),
      speed: [1, 2, 4].includes(Number(drawRaw.speed)) ? Number(drawRaw.speed) : 1,
      complete,
    };

    const mode = draw.active ? 'draw' : 'select';
    const selectedClubId = cc.selectedClubId != null
      ? Number(cc.selectedClubId)
      : (clubs[0]?.clubId ?? null);
    const selectedClub = clubs.find((c) => c.clubId === selectedClubId) ?? null;

    const actions = [];
    if (mode === 'draw') {
      actions.push({ type: 'TOGGLE_DRAW_PAUSE' });
      [1, 2, 4].forEach((speed) => actions.push({ type: 'SET_DRAW_SPEED', speed }));
      if (!draw.complete) actions.push({ type: 'REVEAL_ALL_CLUBS' });
      if (draw.complete) actions.push({ type: 'PROCEED_FROM_DRAW' });
    } else {
      clubs.forEach((c) => actions.push({ type: 'SELECT_CLUB', clubId: c.clubId }));
      if (selectedClub) actions.push({ type: 'CONFIRM_CLUB', clubId: selectedClub.clubId });
    }

    return { mode, draw, clubs, selectedClubId, selectedClub, actions };
  }

  function dispatchChooseClubAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Choose Club action.' };
    }
    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    state.chooseClub = state.chooseClub || {};
    state.chooseClub.draw = state.chooseClub.draw || {};

    switch (action.type) {
      case 'SELECT_CLUB':
        state.chooseClub.selectedClubId = action.clubId;
        break;
      case 'CONFIRM_CLUB':
        state.confirmationsGuides = state.confirmationsGuides || {};
        state.confirmationsGuides.dialogType = 'club-confirm';
        if (X?.dispatch) X.dispatch('clubConfirm', [action.clubId]);
        break;
      case 'TOGGLE_DRAW_PAUSE':
        state.chooseClub.draw.paused = !state.chooseClub.draw.paused;
        break;
      case 'SET_DRAW_SPEED':
        state.chooseClub.draw.speed = action.speed;
        break;
      case 'REVEAL_ALL_CLUBS':
        state.chooseClub.draw.revealedCount = state.chooseClub.draw.totalCount || 8;
        state.chooseClub.draw.complete = true;
        break;
      case 'PROCEED_FROM_DRAW':
        state.chooseClub.draw.active = false;
        state.chooseClub.mode = 'select';
        break;
      default:
        return { ok: false, error: `Unhandled Choose Club action: ${action.type}` };
    }
    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  // --- @03. 5-Day Player Pool Signings ---
  function buildSigningWindowViewModel(overrideState) {
    const state = getState(overrideState);
    const sw = state.signingWindow || {};
    const day = Number(sw.day ?? 1);
    const totalDays = Number(sw.totalDays ?? 5);
    const complete = Boolean(sw.complete ?? day >= totalDays);
    const activeFilter = ['all', 'signed', 'declined'].includes(sw.activeFilter) ? sw.activeFilter : 'all';

    const wireEntries = (Array.isArray(sw.wireEntries) ? sw.wireEntries : []).map((e, idx) => ({
      id: String(e.id ?? `wire-${idx}`),
      day: Number(e.day ?? 1),
      playerName: String(e.playerName ?? ''),
      clubShortName: String(e.clubShortName ?? ''),
      status: e.status === 'declined' ? 'declined' : 'signed',
      headline: String(e.headline ?? ''),
    }));

    const filteredWire = activeFilter === 'all'
      ? wireEntries
      : wireEntries.filter((e) => e.status === activeFilter);

    const actions = [
      { type: 'SET_WIRE_FILTER', filter: 'all' },
      { type: 'SET_WIRE_FILTER', filter: 'signed' },
      { type: 'SET_WIRE_FILTER', filter: 'declined' },
      { type: 'SET_SPEED', speed: 1 },
      { type: 'SET_SPEED', speed: 2 },
      { type: 'SET_SPEED', speed: 4 },
      { type: 'START_WINDOW' },
      { type: 'PAUSE_RESUME' },
      { type: 'ADVANCE_DAY' },
    ];
    if (complete) actions.push({ type: 'ENTER_DRAFT_LOTTERY' });

    return {
      day,
      totalDays,
      started: Boolean(sw.started),
      running: Boolean(sw.running),
      complete,
      speed: [1, 2, 4].includes(Number(sw.speed)) ? Number(sw.speed) : 1,
      joinedCount: Number(sw.joinedCount ?? wireEntries.filter((e) => e.status === 'signed').length),
      declinedCount: Number(sw.declinedCount ?? wireEntries.filter((e) => e.status === 'declined').length),
      activeFilter,
      wireEntries,
      filteredWire,
      actions,
    };
  }

  function dispatchSigningWindowAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Signing Window action.' };
    }
    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    state.signingWindow = state.signingWindow || {};

    switch (action.type) {
      case 'SET_WIRE_FILTER':
        state.signingWindow.activeFilter = action.filter;
        break;
      case 'SET_SPEED':
        state.signingWindow.speed = action.speed;
        break;
      case 'START_WINDOW':
        state.signingWindow.started = true;
        state.signingWindow.running = true;
        break;
      case 'PAUSE_RESUME':
        state.signingWindow.running = !state.signingWindow.running;
        break;
      case 'ADVANCE_DAY': {
        const nextDay = Math.min(Number(state.signingWindow.totalDays ?? 5), Number(state.signingWindow.day ?? 1) + 1);
        state.signingWindow.day = nextDay;
        if (nextDay >= Number(state.signingWindow.totalDays ?? 5)) {
          state.signingWindow.complete = true;
          state.signingWindow.running = false;
        }
        break;
      }
      case 'ENTER_DRAFT_LOTTERY':
        if (X?.dispatch) X.dispatch('draft');
        break;
      default:
        return { ok: false, error: `Unhandled Signing Window action: ${action.type}` };
    }
    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCEarlyScreens = {
      title: { buildTitleViewModel, dispatchTitleAction },
      chooseClub: { buildChooseClubViewModel, dispatchChooseClubAction },
      signingWindow: { buildSigningWindowViewModel, dispatchSigningWindowAction },
    };
  }
})();
