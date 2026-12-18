(function () {
  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  function normalizeSide(raw, fallbackClubId, fallbackName, fallbackShort) {
    const s = raw || {};
    return {
      clubId: Number(s.clubId ?? fallbackClubId ?? 0),
      clubName: String(s.clubName ?? fallbackName ?? ''),
      shortName: String(s.shortName ?? fallbackShort ?? ''),
      playerSlot1Id: s.playerSlot1Id != null ? Number(s.playerSlot1Id) : null,
      playerSlot2Id: s.playerSlot2Id != null ? Number(s.playerSlot2Id) : null,
      pickRound1Id: s.pickRound1Id != null ? String(s.pickRound1Id) : null,
      pickRound2Id: s.pickRound2Id != null ? String(s.pickRound2Id) : null,
      availablePlayers: (Array.isArray(s.availablePlayers) ? s.availablePlayers : []).map((p) => ({
        id: Number(p.id ?? p.playerId ?? 0),
        label: String(p.label ?? p.name ?? ''),
        ...(p.role ? { role: String(p.role).toUpperCase() } : {}),
        ...(p.ovr != null ? { ovr: Number(p.ovr) } : {}),
        ...(p.isKeeper != null ? { isKeeper: Boolean(p.isKeeper) } : {}),
      })),
      availablePicks: (Array.isArray(s.availablePicks) ? s.availablePicks : []).map((pk) => ({
        pickId: String(pk.pickId ?? pk.id ?? ''),
        round: Number(pk.round) === 2 ? 2 : 1,
        label: String(pk.label ?? ''),
        ...(pk.overallPick != null ? { overallPick: Number(pk.overallPick) } : {}),
      })),
    };
  }

  function buildTradePreMatchViewModel(overrideState) {
    const state = getState(overrideState);
    const tp = state.tradePreMatch || {};
    const mode = ['trade', 'preview', 'toss'].includes(tp.mode) ? tp.mode : 'preview';

    let trade = null;
    if (tp.trade || mode === 'trade') {
      const t = tp.trade || {};
      const evalRaw = t.evaluation || {};
      const keeperWarning = Boolean(evalRaw.keeperWarning);
      const userHasAsset =
        t.userSide?.playerSlot1Id != null ||
        t.userSide?.playerSlot2Id != null ||
        t.userSide?.pickRound1Id != null ||
        t.userSide?.pickRound2Id != null;
      const partnerHasAsset =
        t.partnerSide?.playerSlot1Id != null ||
        t.partnerSide?.playerSlot2Id != null ||
        t.partnerSide?.pickRound1Id != null ||
        t.partnerSide?.pickRound2Id != null;
      const tradesRemaining = Number(t.tradesRemaining ?? 2);
      const canReviewOffer = Boolean(
        evalRaw.canReviewOffer != null
          ? evalRaw.canReviewOffer
          : (tradesRemaining > 0 && userHasAsset && partnerHasAsset && !evalRaw.blocked)
      );

      trade = {
        tradesRemaining,
        tradesLimit: Number(t.tradesLimit ?? 2),
        departuresRemaining: Number(t.departuresRemaining ?? 2),
        rulesNote: String(t.rulesNote ?? 'Up to 2 players per side. Round 1 & 2 picks available when draft lottery is active.'),
        draftLotteryActive: Boolean(t.draftLotteryActive),
        partnerOptions: (Array.isArray(t.partnerOptions) ? t.partnerOptions : []).map((o) => ({
          clubId: Number(o.clubId ?? o.id ?? 0),
          clubName: String(o.clubName ?? o.name ?? ''),
          shortName: String(o.shortName ?? o.abbr ?? ''),
        })),
        userSide: normalizeSide(t.userSide, state.userClubId, state.userClub?.name, state.userClub?.shortName),
        partnerSide: normalizeSide(t.partnerSide, 0, 'Partner Club', 'PRT'),
        evaluation: {
          severity: ['ok', 'warning', 'error'].includes(evalRaw.severity)
            ? evalRaw.severity
            : (keeperWarning ? 'warning' : (canReviewOffer ? 'ok' : 'error')),
          message: String(
            evalRaw.message ??
            (keeperWarning
              ? 'Warning: Trade leaves squad without a backup wicketkeeper.'
              : canReviewOffer
                ? 'Trade package is balanced and ready to review.'
                : 'Select at least one asset on each side to review offer.')
          ),
          keeperWarning,
          canReviewOffer,
        },
      };
    }

    let preview = null;
    if (tp.preview || mode === 'preview') {
      const pv = tp.preview || {};
      preview = {
        fixtureId: String(pv.fixtureId ?? ''),
        roundLabel: String(pv.roundLabel ?? 'Match Preview'),
        homeTeam: {
          name: String(pv.homeTeam?.name ?? 'Home'),
          shortName: String(pv.homeTeam?.shortName ?? 'HOM'),
          recordText: String(pv.homeTeam?.recordText ?? '0-0'),
        },
        awayTeam: {
          name: String(pv.awayTeam?.name ?? 'Away'),
          shortName: String(pv.awayTeam?.shortName ?? 'AWY'),
          recordText: String(pv.awayTeam?.recordText ?? '0-0'),
        },
        venue: String(pv.venue ?? ''),
        weatherForecast: String(pv.weatherForecast ?? 'Clear'),
        pitchSummary: String(pv.pitchSummary ?? ''),
        pitchTraits: (Array.isArray(pv.pitchTraits) ? pv.pitchTraits : []).map((m, i) => ({
          key: String(m.key ?? `trait-${i}`),
          label: String(m.label ?? ''),
          value: Number(m.value ?? 50),
        })),
      };
    }

    let toss = null;
    if (tp.toss || mode === 'toss') {
      const ts = tp.toss || {};
      toss = {
        fixtureId: String(ts.fixtureId ?? ''),
        venue: String(ts.venue ?? ''),
        winnerClubName: String(ts.winnerClubName ?? ''),
        winnerShortName: String(ts.winnerShortName ?? ''),
        userWonToss: Boolean(ts.userWonToss),
        pitchSummary: String(ts.pitchSummary ?? ''),
        conditionsText: String(ts.conditionsText ?? ''),
        rainRiskText: String(ts.rainRiskText ?? 'Low rain risk'),
      };
    }

    const actions = [{ type: 'CLOSE_MODAL' }];
    if (mode === 'trade' && trade) {
      trade.partnerOptions.forEach((p) => {
        actions.push({ type: 'SELECT_TRADE_PARTNER', clubId: p.clubId });
      });
      ['user', 'partner'].forEach((side) => {
        actions.push({ type: 'SET_TRADE_PLAYER', side, slot: 1, playerId: null });
        actions.push({ type: 'SET_TRADE_PLAYER', side, slot: 2, playerId: null });
        if (trade.draftLotteryActive) {
          actions.push({ type: 'SET_TRADE_PICK', side, round: 1, pickId: null });
          actions.push({ type: 'SET_TRADE_PICK', side, round: 2, pickId: null });
        }
      });
      if (trade.evaluation.canReviewOffer) {
        actions.push({ type: 'REVIEW_TRADE_OFFER' });
      }
      actions.push({ type: 'CANCEL_TRADE' });
    } else if (mode === 'preview') {
      actions.push({ type: 'GO_TO_TOSS' });
      actions.push({ type: 'EDIT_PLAYING_XI' });
    } else if (mode === 'toss' && toss?.userWonToss) {
      actions.push({ type: 'CHOOSE_TOSS_DECISION', decision: 'bat' });
      actions.push({ type: 'CHOOSE_TOSS_DECISION', decision: 'field' });
    }

    return {
      mode,
      trade,
      preview,
      toss,
      actions,
    };
  }

  function dispatchTradePreMatchAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Trade/Pre-Match action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildTradePreMatchViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'SELECT_TRADE_PARTNER') return a.clubId === action.clubId;
      if (action.type === 'SET_TRADE_PLAYER') return a.side === action.side && a.slot === action.slot;
      if (action.type === 'SET_TRADE_PICK') return a.side === action.side && a.round === action.round;
      if (action.type === 'CHOOSE_TOSS_DECISION') return a.decision === action.decision;
      return true;
    });

    if (!allowed) {
      throw new Error(`Illegal Trade/Pre-Match action ${action.type}`);
    }

    if (typeof engineOverride?.applyTradePreMatchAction === 'function') {
      engineOverride.applyTradePreMatchAction(action);
      return { ok: true };
    }

    state.tradePreMatch = state.tradePreMatch || {};
    switch (action.type) {
      case 'SELECT_TRADE_PARTNER':
        if (state.tradePreMatch.trade?.partnerSide) {
          state.tradePreMatch.trade.partnerSide.clubId = action.clubId;
        }
        break;
      case 'SET_TRADE_PLAYER': {
        const sideObj = action.side === 'user'
          ? state.tradePreMatch.trade?.userSide
          : state.tradePreMatch.trade?.partnerSide;
        if (sideObj) {
          sideObj[action.slot === 1 ? 'playerSlot1Id' : 'playerSlot2Id'] = action.playerId;
        }
        break;
      }
      case 'SET_TRADE_PICK': {
        const sideObj = action.side === 'user'
          ? state.tradePreMatch.trade?.userSide
          : state.tradePreMatch.trade?.partnerSide;
        if (sideObj) {
          sideObj[action.round === 1 ? 'pickRound1Id' : 'pickRound2Id'] = action.pickId;
        }
        break;
      }
      case 'REVIEW_TRADE_OFFER':
        if (typeof G?.reviewTradeOffer === 'function') G.reviewTradeOffer();
        else if (X?.dispatch) X.dispatch('reviewTrade');
        break;
      case 'CANCEL_TRADE':
      case 'CLOSE_MODAL':
        if (X?.dispatch) X.dispatch('closeModal');
        break;
      case 'GO_TO_TOSS':
        state.tradePreMatch.mode = 'toss';
        if (X?.dispatch) X.dispatch('toss');
        break;
      case 'EDIT_PLAYING_XI':
        if (X?.dispatch) X.dispatch('team');
        break;
      case 'CHOOSE_TOSS_DECISION':
        if (typeof G?.chooseTossDecision === 'function') G.chooseTossDecision(action.decision);
        else if (X?.dispatch) X.dispatch('tossDecision', [action.decision]);
        break;
      default:
        return { ok: false, error: `Unhandled Trade/Pre-Match action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCTradePreMatch = {
      buildTradePreMatchViewModel,
      dispatchTradePreMatchAction,
      model: buildTradePreMatchViewModel,
      dispatch: dispatchTradePreMatchAction,
    };
  }
})();
