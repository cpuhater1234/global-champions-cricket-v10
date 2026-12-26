(function () {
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

  // v10.41: canonical 90/80/65 tiers (Elite/Good/Fair/Low), replacing
  // the frozen adapter's 88/72/64 Elite/Star/Core/Squad/Fringe drift.
  // A recorded tier is honoured only if it already uses canonical names;
  // legacy labels from older saves are recomputed from the rating.
  function resolveOvrTier(ovr) {
    const v = Number(ovr ?? 0);
    if (v >= 90) return 'Elite';
    if (v >= 80) return 'Good';
    if (v >= 65) return 'Fair';
    return 'Low';
  }

  function formatRate(val) {
    if (val == null || !Number.isFinite(Number(val))) return null;
    return Number(val).toFixed(2);
  }

  function buildPlayerDossierViewModel(overrideState) {
    const state = getState(overrideState);
    const d = state.playerDossier || state.activeDossier || {};
    const p = d.player || d;
    const playerId = Number(p.playerId ?? p.id ?? 0);
    const ovr = Number(p.ovr ?? p.overall ?? 0);
    const injured = Boolean(p.injuryStatus === 'OUT' || p.injuredOut || p.outInjured || p.injured);

    const managementRaw = d.managementPlayerData ?? p.managementPlayerData ?? null;
    const hasManagement = Boolean(managementRaw);
    const availableTabs = hasManagement
      ? ['skills', 'phases', 'career', 'management']
      : ['skills', 'phases', 'career'];

    const requestedTab = String(d.activeTab || 'skills');
    const activeTab = availableTabs.includes(requestedTab) ? requestedTab : 'skills';

    const identity = {
      playerId,
      name: String(p.name ?? 'Unknown Player'),
      clubShortName: String(p.clubShortName ?? p.abbr ?? ''),
      role: normalizeRole(p.role),
      country: String(p.country ?? p.nationality ?? 'AUS'),
      age: Number(p.age ?? 25),
      careerStage: String(p.careerStage ?? 'Prime'),
      ovr,
      ovrTier: ['Elite', 'Good', 'Fair', 'Low'].includes(p.ovrTier) ? p.ovrTier : resolveOvrTier(ovr),
      form: String(p.form ?? 'Steady'),
      injured,
      injuryStatus: injured ? 'OUT' : 'FIT',
      injuryLabel: injured ? String(p.injuryLabel ?? 'Unavailable (OUT)') : null,
    };

    const rawSkills = Array.isArray(d.playerSkillsData)
      ? d.playerSkillsData
      : Array.isArray(p.skills)
        ? p.skills
        : [];
    const skills = rawSkills.map((s, idx) => ({
      key: String(s.key ?? `skill-${idx}`),
      label: String(s.label ?? ''),
      value: Number(s.value ?? 0),
      group: ['core', 'batting', 'bowling', 'fielding'].includes(s.group) ? s.group : 'core',
    }));

    const xiIds = Array.isArray(state.playingXIIds) ? state.playingXIIds.map(Number) : [];
    const xiIdx = d.battingOrderIndex != null ? Number(d.battingOrderIndex) : xiIds.indexOf(playerId);
    const battingOrderStepper =
      xiIdx >= 0 && xiIds.length > 0
        ? {
            currentSlot: xiIdx + 1,
            totalSlots: xiIds.length,
            canMoveUp: xiIdx > 0,
            canMoveDown: xiIdx < xiIds.length - 1,
          }
        : null;

    const phasesRaw = d.playerPhasesData ?? p.phases ?? {};
    const mapPhaseList = (arr) =>
      (Array.isArray(arr) ? arr : []).map((row) => ({
        phase: String(row.phase ?? 'Middle'),
        primaryValue: String(row.primaryValue ?? ''),
        secondaryValue: String(row.secondaryValue ?? ''),
        rating: Number(row.rating ?? 0),
      }));
    const battingPhases = mapPhaseList(phasesRaw.batting);
    const bowlingPhases = mapPhaseList(phasesRaw.bowling);

    const rec = d.playerRecordData ?? p.recordData ?? {};
    const mapStatLine = (src, label) => {
      if (!src) return null;
      return {
        label,
        matches: Number(src.matches ?? src.m ?? 0),
        runs: Number(src.runs ?? 0),
        battingAvg: formatRate(src.battingAvg ?? src.avg),
        strikeRate: formatRate(src.strikeRate ?? src.sr),
        wickets: Number(src.wickets ?? 0),
        economy: formatRate(src.economy ?? src.econ),
        bowlingAvg: formatRate(src.bowlingAvg ?? src.bowlAvg),
      };
    };

    const latestSeason = mapStatLine(rec.latestSeason, 'Latest Season');
    const careerTotals = mapStatLine(rec.careerTotals ?? rec.career, 'Career');

    const management = hasManagement
      ? {
          contractYearsRemaining: Number(managementRaw.contractYearsRemaining ?? 1),
          salaryText: String(managementRaw.salaryText ?? ''),
          morale: String(managementRaw.morale ?? 'Composed'),
          fitnessPct: Number(managementRaw.fitnessPct ?? 100),
          workloadStatus: String(managementRaw.workloadStatus ?? 'Fresh'),
          tradeValueText: String(managementRaw.tradeValueText ?? ''),
          notes: Array.isArray(managementRaw.notes) ? managementRaw.notes.map(String) : [],
        }
      : null;

    const context = String(d.context || '');
    let primaryFooterAction = null;
    let primaryFooterLabel = null;

    if (context === 'draft' && d.canDraft !== false) {
      primaryFooterAction = { type: 'DRAFT_PLAYER', playerId };
      primaryFooterLabel = `Pick ${identity.name}`;
    } else if (context === 'playing-xi') {
      if (injured && xiIdx >= 0) {
        primaryFooterAction = { type: 'OPEN_INJURY_COVER', playerId };
        primaryFooterLabel = 'Find Cover';
      } else if (!injured && xiIdx < 0 && xiIds.length < 11) {
        primaryFooterAction = { type: 'ADD_TO_XI', playerId };
        primaryFooterLabel = 'Select for XI';
      } else if (!injured && xiIdx < 0 && xiIds.length >= 11) {
        primaryFooterAction = { type: 'BEGIN_SWAP', playerId };
        primaryFooterLabel = 'Swap into XI';
      }
    }

    const actions = availableTabs
      .map((tab) => ({ type: 'SELECT_TAB', tab }))
      .concat([{ type: 'CLOSE_DOSSIER' }]);

    if (primaryFooterAction) {
      actions.push(primaryFooterAction);
    }
    if (battingOrderStepper) {
      if (battingOrderStepper.canMoveUp) {
        actions.push({ type: 'MOVE_BATTING_SLOT', playerId, direction: 'up' });
      }
      if (battingOrderStepper.canMoveDown) {
        actions.push({ type: 'MOVE_BATTING_SLOT', playerId, direction: 'down' });
      }
    }

    return {
      activeTab,
      availableTabs,
      identity,
      skills,
      battingOrderStepper,
      battingPhases,
      bowlingPhases,
      latestSeason,
      careerTotals,
      management,
      primaryFooterAction,
      primaryFooterLabel,
      actions,
    };
  }

  function dispatchPlayerDossierAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Player Dossier action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildPlayerDossierViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'SELECT_TAB') return a.tab === action.tab;
      if (action.type === 'MOVE_BATTING_SLOT') {
        return a.playerId === action.playerId && a.direction === action.direction;
      }
      return a.playerId == null || a.playerId === action.playerId;
    });

    if (!allowed) {
      throw new Error(`Illegal Player Dossier action ${action.type}`);
    }

    if (typeof engineOverride?.applyPlayerDossierAction === 'function') {
      engineOverride.applyPlayerDossierAction(action);
      return { ok: true };
    }

    state.playerDossier = state.playerDossier || {};
    switch (action.type) {
      case 'SELECT_TAB':
        state.playerDossier.activeTab = action.tab;
        break;
      case 'CLOSE_DOSSIER':
        if (typeof G?.closeDossier === 'function') G.closeDossier();
        else if (X?.dispatch) X.dispatch('closeModal');
        break;
      case 'DRAFT_PLAYER':
        if (typeof window !== 'undefined' && window.GCCDraft?.dispatch) {
          window.GCCDraft.dispatch({ type: 'DRAFT_PLAYER', playerId: action.playerId });
        } else if (typeof G?.draftPlayer === 'function') {
          G.draftPlayer(action.playerId);
        }
        break;
      case 'ADD_TO_XI':
        if (typeof window !== 'undefined' && window.GCCPlayingXI?.dispatch) {
          window.GCCPlayingXI.dispatch({ type: 'ADD_TO_XI', playerId: action.playerId });
        }
        break;
      case 'BEGIN_SWAP':
        if (typeof window !== 'undefined' && window.GCCPlayingXI?.dispatch) {
          window.GCCPlayingXI.dispatch({ type: 'BEGIN_SWAP', playerId: action.playerId });
        }
        break;
      case 'OPEN_INJURY_COVER':
        if (X?.dispatch) X.dispatch('team');
        break;
      case 'MOVE_BATTING_SLOT':
        if (typeof window !== 'undefined' && window.GCCPlayingXI?.dispatch) {
          window.GCCPlayingXI.dispatch({
            type: 'MOVE_BATTING_SLOT',
            playerId: action.playerId,
            direction: action.direction,
          });
        }
        break;
      default:
        return { ok: false, error: `Unhandled Player Dossier action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCPlayerDossier = {
      buildPlayerDossierViewModel,
      dispatchPlayerDossierAction,
      model: buildPlayerDossierViewModel,
      dispatch: dispatchPlayerDossierAction,
    };
  }
})();
