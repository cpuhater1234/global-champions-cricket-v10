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

  const LEVEL_TEXT = { high: 'High', mid: 'Medium', low: 'Low' };

  function toConditionBand(key, label, raw) {
    if (raw && typeof raw === 'object') {
      const level = toConditionLevel(raw.level ?? raw.score ?? raw.value);
      return {
        key,
        label,
        level,
        valueText: String(raw.valueText ?? raw.label ?? LEVEL_TEXT[level]),
      };
    }
    const level = toConditionLevel(raw);
    return { key, label, level, valueText: LEVEL_TEXT[level] };
  }

  function toSpeed(val) {
    const n = Number(val ?? 1);
    return (n === 2 || n === 4) ? n : 1;
  }

  function hasSavedCareer(state, engineOverride) {
    const G = getEngine(engineOverride);
    if (typeof G?.hasSave === 'function') return Boolean(G.hasSave());
    if (state.saveInfo?.saved != null) return Boolean(state.saveInfo.saved);
    return Boolean(state.userClub && (Number(state.year) > 0 || Number(state.round) > 0));
  }

  function ensureConfirmationDialog(state, dialogType) {
    state.confirmationsGuides = state.confirmationsGuides || {};
    if (state.confirmationsGuides.dialogType !== dialogType) {
      state.confirmationsGuides.dialogType = dialogType;
    }
  }

  function buildTitleViewModel(overrideState, engineOverride) {
    const state = getState(overrideState, engineOverride);
    const ts = state.titleScreen || {};
    const saved = ts.saved != null ? Boolean(ts.saved) : hasSavedCareer(state, engineOverride);
    const saveInfo = {
      saved,
      saveKey: String(ts.saveKey ?? state.saveInfo?.saveKey ?? 'gcc-save-v10'),
      clubName: ts.clubName != null ? String(ts.clubName) : (state.userClub?.name != null ? String(state.userClub.name) : null),
      seasonLabel: ts.seasonLabel != null ? String(ts.seasonLabel) : (state.year != null ? String(state.year) : null),
      resumeNote: ts.resumeNote != null ? String(ts.resumeNote) : (state.saveInfo?.updatedAt ? `Autosaved ${state.saveInfo.updatedAt}` : null),
      storageBlocked: Boolean(ts.storageBlocked ?? state.storageWarning ?? false),
      hasSilentRecoveryCheckpoint: Boolean(ts.hasSilentRecoveryCheckpoint ?? state.saveInfo?.hasCheckpoint ?? false),
    };

    const actions = [];
    if (saved) actions.push({ type: 'CONTINUE_CAREER' });
    actions.push({ type: 'NEW_CAREER' });
    actions.push({ type: 'OPEN_GUIDE' });

    return {
      title: String(ts.title ?? state.title ?? 'Global Champions Cricket'),
      subtitle: String(ts.subtitle ?? state.subtitle ?? 'Inaugural Season'),
      saveInfo,
      primaryCta: saved ? 'CONTINUE_CAREER' : 'NEW_CAREER',
      continueDisabled: !saved,
      storageWarning: state.storageWarning ? String(state.storageWarning) : null,
      actions,
    };
  }

  function mapClub(c, idx) {
    const shortName = String(c.shortName ?? c.abbr ?? c.name ?? `C${idx + 1}`).toUpperCase();
    return {
      clubId: Number(c.clubId ?? c.id ?? idx + 1),
      clubName: String(c.clubName ?? c.name ?? shortName),
      shortName,
      isExpansion: Boolean(c.isExpansion),
      ground: String(c.ground ?? c.venue ?? ''),
      traitPill: String(c.traitPill ?? c.identityTag ?? c.style ?? 'Balanced'),
      groundRead: String(c.groundRead ?? c.pitchTrait ?? c.pitch ?? ''),
      plan: String(c.plan ?? c.blurb ?? c.summary ?? ''),
      conditionBands: [
        toConditionBand('pace_carry', 'Pace & carry', c.paceCarry ?? c.batting ?? c.bat ?? 60),
        toConditionBand('spin_grip', 'Spin & grip', c.spinGrip ?? c.bowling ?? c.bowl ?? 60),
        toConditionBand('boundaries', 'Boundaries', c.boundaries ?? c.conditions ?? c.pace ?? 55),
      ],
    };
  }

  function deriveDraw(state, clubs) {
    const revealedList = Array.isArray(state.revealedClubs) ? state.revealedClubs.map(String) : [];
    const revealedCount = revealedList.length > 0
      ? clubs.filter((c) => revealedList.includes(c.shortName)).length
      : 0;
    return {
      active: true,
      revealedCount,
      totalCount: clubs.length,
      paused: false,
      speed: 1,
      complete: clubs.length > 0 && revealedCount >= clubs.length,
    };
  }

  function buildChooseClubViewModel(overrideState, engineOverride) {
    const state = getState(overrideState, engineOverride);
    const X = getHost(engineOverride);
    const cc = state.chooseClub || null;
    const clubsRaw = cc && Array.isArray(cc.clubs) && cc.clubs.length > 0
      ? cc.clubs
      : getClubs(state, engineOverride);
    const clubs = clubsRaw.map(mapClub);

    const draw = cc?.draw
      ? {
          active: Boolean(cc.draw.active ?? true),
          revealedCount: Math.min(clubs.length, Math.max(0, Number(cc.draw.revealedCount ?? 0))),
          totalCount: Math.min(clubs.length, Math.max(0, Number(cc.draw.totalCount ?? clubs.length))),
          paused: Boolean(cc.draw.paused),
          speed: toSpeed(cc.draw.speed),
          complete: Boolean(cc.draw.complete),
        }
      : deriveDraw(state, clubs);

    const matchedByUserClub = state.userClub
      ? clubs.find((c) => c.shortName === String(state.userClub.abbr ?? '').toUpperCase()) || null
      : null;
    const selectedClubId = cc?.selectedClubId != null
      ? Number(cc.selectedClubId)
      : (matchedByUserClub ? matchedByUserClub.clubId : null);
    const selectedClub = clubs.find((c) => c.clubId === selectedClubId) || matchedByUserClub || null;

    let mode = cc?.mode != null ? String(cc.mode) : null;
    if (mode !== 'draw' && mode !== 'select') {
      mode = (X?.ui?.view === 'club' || selectedClub) ? 'select' : 'draw';
    }

    const actions = [];
    if (mode === 'draw') {
      actions.push({ type: 'TOGGLE_DRAW_PAUSE' });
      actions.push({ type: 'SET_DRAW_SPEED', speed: 1 });
      actions.push({ type: 'SET_DRAW_SPEED', speed: 2 });
      actions.push({ type: 'SET_DRAW_SPEED', speed: 4 });
      if (!draw.complete) actions.push({ type: 'REVEAL_ALL_CLUBS' });
      actions.push({ type: 'PROCEED_FROM_DRAW' });
    }
    clubs.forEach((c) => actions.push({ type: 'SELECT_CLUB', clubId: c.clubId }));
    if (selectedClub) actions.push({ type: 'CONFIRM_CLUB', clubId: selectedClub.clubId });

    return {
      mode,
      draw,
      clubs,
      selectedClubId: selectedClub ? selectedClub.clubId : null,
      selectedClub,
      actions,
    };
  }

  function mapWireEntry(entry, idx, fallbackDay) {
    const status = entry.status === 'declined' || entry.type === 'declined' ? 'declined' : 'signed';
    return {
      id: String(entry.id ?? `wire-${idx}`),
      day: Number(entry.day ?? fallbackDay),
      playerName: String(entry.playerName ?? entry.headline ?? entry.text ?? ''),
      clubShortName: String(entry.clubShortName ?? entry.clubName ?? ''),
      status,
      headline: String(entry.headline ?? entry.text ?? entry.detail ?? ''),
    };
  }

  function buildSigningWindowViewModel(overrideState, engineOverride) {
    const state = getState(overrideState, engineOverride);
    const sw = state.signingWindow || state.recruit || {};
    const day = Number(sw.day ?? 1);
    const totalDays = Number(sw.totalDays ?? 5);
    const started = sw.started != null ? Boolean(sw.started) : day > 0;
    const running = sw.running != null ? Boolean(sw.running) : !sw.paused;
    const complete = sw.complete != null ? Boolean(sw.complete) : (started && day >= totalDays);
    const rawFilter = sw.activeFilter ?? sw.wireFilter ?? 'all';
    const activeFilter = (rawFilter === 'signed' || rawFilter === 'declined') ? rawFilter : 'all';

    const rawWire = Array.isArray(sw.wireEntries)
      ? sw.wireEntries
      : Array.isArray(sw.wire)
        ? sw.wire
        : Array.isArray(state.log)
          ? state.log.filter((e) => e && (e.type === 'signed' || e.type === 'declined' || e.kind === 'signing'))
          : [];

    const wireEntries = rawWire.map((entry, idx) => mapWireEntry(entry, idx, day));
    const joinedCount = wireEntries.filter((w) => w.status === 'signed').length;
    const declinedCount = wireEntries.filter((w) => w.status === 'declined').length;
    const filteredWire = activeFilter === 'all'
      ? wireEntries
      : wireEntries.filter((w) => w.status === activeFilter);

    const actions = [
      { type: 'SET_WIRE_FILTER', filter: 'all' },
      { type: 'SET_WIRE_FILTER', filter: 'signed' },
      { type: 'SET_WIRE_FILTER', filter: 'declined' },
    ];
    if (!started) actions.push({ type: 'START_WINDOW' });
    actions.push({ type: 'SET_SPEED', speed: 1 });
    actions.push({ type: 'SET_SPEED', speed: 2 });
    actions.push({ type: 'SET_SPEED', speed: 4 });
    if (started && !complete) actions.push({ type: 'ADVANCE_DAY' });
    actions.push({ type: 'PAUSE_RESUME' });
    if (complete) actions.push({ type: 'ENTER_DRAFT_LOTTERY' });

    return {
      day,
      totalDays,
      started,
      running,
      complete,
      speed: toSpeed(sw.speed),
      joinedCount,
      declinedCount,
      activeFilter,
      wireEntries,
      filteredWire,
      actions,
    };
  }

  function dispatchTitleAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') return { ok: false, error: 'Invalid title action.' };
    const G = getEngine(engineOverride);
    const X = getHost(engineOverride);
    const state = getState(null, engineOverride);
    const call = (cmd, args) => {
      if (typeof X?.dispatch === 'function') return X.dispatch(cmd, args);
      throw new Error(`Host dispatch ${cmd} is unavailable`);
    };

    switch (action.type) {
      case 'CONTINUE_CAREER': {
        if (typeof G?.recoverSaveSilently === 'function') G.recoverSaveSilently();
        if (typeof G?.continueCareer === 'function') G.continueCareer();
        else call('continue');
        break;
      }
      case 'NEW_CAREER': {
        call('play');
        ensureConfirmationDialog(state, 'career-choice');
        break;
      }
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
    const cc = state.chooseClub || (state.chooseClub = {});
    const call = (cmd, args) => {
      if (typeof X?.dispatch === 'function') return X.dispatch(cmd, args);
      throw new Error(`Host dispatch ${cmd} is unavailable`);
    };

    switch (action.type) {
      case 'TOGGLE_DRAW_PAUSE':
        call('toggleDrawPause');
        if (cc.draw) cc.draw.paused = !cc.draw.paused;
        break;
      case 'SET_DRAW_SPEED':
        call('setDrawSpeed', [action.speed]);
        if (cc.draw) cc.draw.speed = toSpeed(action.speed);
        break;
      case 'REVEAL_ALL_CLUBS': {
        const before = Number(cc.draw?.revealedCount ?? 0);
        const remaining = Math.max(0, Math.min(vm.clubs.length, vm.draw.totalCount) - before);
        if (remaining === 0) call('revealClub');
        else for (let i = 0; i < remaining; i += 1) call('revealClub');
        if (cc.draw && Number(cc.draw.revealedCount ?? before) === before) {
          cc.draw.revealedCount = vm.draw.totalCount;
          cc.draw.complete = true;
        }
        break;
      }
      case 'PROCEED_FROM_DRAW':
        call('world');
        if (cc.mode !== 'select') cc.mode = 'select';
        break;
      case 'SELECT_CLUB': {
        const club = vm.clubs.find((c) => c.clubId === action.clubId);
        if (!club) return { ok: false, error: `Unknown clubId: ${action.clubId}` };
        call('club', [club.shortName]);
        cc.selectedClubId = club.clubId;
        break;
      }
      case 'CONFIRM_CLUB': {
        const club = vm.clubs.find((c) => c.clubId === action.clubId);
        if (!club) return { ok: false, error: `Unknown clubId: ${action.clubId}` };
        if (typeof G?.confirmClub === 'function') G.confirmClub(club.shortName);
        else call('confirmClub', [club.shortName]);
        ensureConfirmationDialog(state, 'club-confirm');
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
    const sw = state.signingWindow || state.recruit || (state.signingWindow = {});
    const call = (cmd, args) => {
      if (typeof X?.dispatch === 'function') return X.dispatch(cmd, args);
      throw new Error(`Host dispatch ${cmd} is unavailable`);
    };

    switch (action.type) {
      case 'SET_WIRE_FILTER':
        sw.activeFilter = action.filter;
        if ('wireFilter' in sw) sw.wireFilter = action.filter;
        break;
      case 'SET_SPEED':
        call('setSigningSpeed', [action.speed]);
        sw.speed = toSpeed(action.speed);
        break;
      case 'START_WINDOW':
        if (typeof G?.startSigningWindow === 'function') G.startSigningWindow();
        else call('recruit');
        sw.started = true;
        break;
      case 'PAUSE_RESUME':
        call('pauseSigning');
        if (sw.running != null) sw.running = !sw.running;
        else sw.paused = !sw.paused;
        break;
      case 'ADVANCE_DAY': {
        const result = typeof G?.advanceSigningDay === 'function'
          ? G.advanceSigningDay()
          : call('recruit', ['next']);
        if (result === false || result?.ok === false) {
          return { ok: false, error: 'Recruitment day could not be advanced.' };
        }
        break;
      }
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
      title: {
        buildTitleViewModel,
        dispatchTitleAction,
      },
      chooseClub: {
        buildChooseClubViewModel,
        dispatchChooseClubAction,
      },
      signingWindow: {
        buildSigningWindowViewModel,
        dispatchSigningWindowAction,
      },
    };
  }
})();
