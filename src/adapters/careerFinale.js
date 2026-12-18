(function () {
  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  function resolveTierBand(score) {
    const s = Number(score ?? 0);
    if (s >= 850) return 'Hall of Fame';
    if (s >= 700) return 'Dynasty Builder';
    if (s >= 550) return 'Club Legend';
    if (s >= 400) return 'Seasoned Tactician';
    if (s >= 250) return 'Journeyman';
    return 'Challenger';
  }

  function normalizeRole(raw) {
    const r = String(raw || 'BAT').toUpperCase();
    if (r === 'WK' || r === 'KEEPER') return 'WK';
    if (r === 'AR' || r === 'ALL' || r === 'ALLROUNDER') return 'AR';
    if (r === 'BOWL' || r === 'BWL' || r === 'BOWLER') return 'BOWL';
    return 'BAT';
  }

  function canRenderCanvasCard() {
    if (typeof window === 'undefined') return false;
    if (typeof window.GCC?.generateLegacyCard === 'function') return true;
    if (typeof window.legacyShare?.generate === 'function') return true;
    if (typeof document === 'undefined' || typeof document.createElement !== 'function') return false;
    try {
      const canvas = document.createElement('canvas');
      return Boolean(canvas && typeof canvas.getContext === 'function' && canvas.getContext('2d'));
    } catch {
      return false;
    }
  }

  function renderCanvasLegacyCard(vm) {
    if (typeof document === 'undefined' || typeof document.createElement !== 'function') {
      return null;
    }
    const canvas = document.createElement('canvas');
    canvas.width = 1200;
    canvas.height = 630;
    const ctx = canvas.getContext && canvas.getContext('2d');
    if (!ctx) return null;

    ctx.fillStyle = '#0b1220';
    ctx.fillRect(0, 0, 1200, 630);
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(48, 48, 1104, 534);
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 48px sans-serif';
    ctx.fillText('Global Champions Cricket', 88, 130);
    ctx.fillStyle = '#38bdf8';
    ctx.font = 'bold 34px sans-serif';
    ctx.fillText(`${vm.clubName} (${vm.clubShortName}) — ${vm.verdict.tierBand}`, 88, 195);
    ctx.fillStyle = '#facc15';
    ctx.font = 'bold 96px sans-serif';
    ctx.fillText(`${vm.verdict.managerScore} / 1000`, 88, 320);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = '28px sans-serif';
    ctx.fillText(`${vm.verdict.titlesWon} Titles  •  ${vm.verdict.overallRecordText} (${vm.verdict.winPctText})`, 88, 390);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '24px sans-serif';
    ctx.fillText(vm.verdict.headline, 88, 450);

    return typeof canvas.toDataURL === 'function' ? canvas.toDataURL('image/png') : null;
  }

  function buildCareerLegacyViewModel(overrideState) {
    const state = getState(overrideState);
    const leg = state.legacy || state.careerFinale || {};
    const hist = state.historyData || leg.historyData || {};
    const userClubId = Number(state.userClubId ?? state.userClub?.id ?? 0);

    const year = Number(state.year ?? 2026);
    const seasonsCompleted = Number(leg.seasonsCompleted ?? Math.max(1, year - 2007));
    const totalSeasons = Number(leg.totalSeasons ?? 19);
    const titlesWon = Number(leg.titlesWon ?? 0);
    const wins = Number(leg.wins ?? 0);
    const losses = Number(leg.losses ?? 0);
    const totalMatches = Math.max(0, Number(leg.totalMatches ?? wins + losses));
    const winPct = totalMatches > 0 ? ((wins * 100) / totalMatches).toFixed(1) : '0.0';

    const rawScore = Number(leg.managerScore ?? 0);
    const managerScore = Math.max(0, Math.min(1000, Math.round(rawScore)));
    const tierBand = String(leg.tierBand ?? resolveTierBand(managerScore));

    const verdict = {
      managerScore,
      maxScore: 1000,
      tierBand,
      headline: String(leg.verdictHeadline ?? leg.headline ?? `${tierBand} Tenure`),
      narrative: String(
        leg.verdictNarrative ??
        leg.narrative ??
        `Led the club across ${seasonsCompleted} seasons with ${titlesWon} title${titlesWon === 1 ? '' : 's'} and a ${winPct}% win rate.`
      ),
      titlesWon,
      seasonsCompleted,
      totalSeasons,
      overallRecordText: String(leg.overallRecordText ?? `${wins}W - ${losses}L`),
      winPctText: `${winPct}%`,
    };

    const toLeader = (raw) => {
      if (!raw) return null;
      return {
        playerId: Number(raw.playerId ?? raw.id ?? 0),
        name: String(raw.name ?? ''),
        clubShortName: String(raw.clubShortName ?? raw.abbr ?? ''),
        valueText: String(raw.valueText ?? raw.value ?? ''),
        subtitle: String(raw.subtitle ?? ''),
      };
    };

    const leadingRunScorer = toLeader(hist.leadingRunScorer ?? leg.leadingRunScorer);
    const leadingWicketTaker = toLeader(hist.leadingWicketTaker ?? leg.leadingWicketTaker);

    const rawRecords = Array.isArray(hist.leagueRecords)
      ? hist.leagueRecords
      : Array.isArray(leg.leagueRecords)
        ? leg.leagueRecords
        : [];
    const leagueRecords = rawRecords.slice(0, 8).map((rec, idx) => ({
      key: String(rec.key ?? `rec-${idx}`),
      label: String(rec.label ?? ''),
      holderName: String(rec.holderName ?? rec.name ?? ''),
      ...(rec.playerId != null || rec.id != null ? { playerId: Number(rec.playerId ?? rec.id) } : {}),
      clubShortName: String(rec.clubShortName ?? rec.abbr ?? ''),
      valueText: String(rec.valueText ?? rec.value ?? ''),
      seasonText: String(rec.seasonText ?? rec.season ?? ''),
    }));

    const rawHonours = Array.isArray(hist.clubHonours)
      ? hist.clubHonours
      : Array.isArray(leg.clubHonours)
        ? leg.clubHonours
        : [];
    const clubHonours = rawHonours
      .slice()
      .sort((a, b) => Number(b.titles ?? 0) - Number(a.titles ?? 0) || Number(b.wins ?? 0) - Number(a.wins ?? 0))
      .slice(0, 8)
      .map((c, idx) => {
        const cid = Number(c.clubId ?? c.id ?? idx + 1);
        return {
          rank: idx + 1,
          clubId: cid,
          clubName: String(c.clubName ?? c.name ?? ''),
          shortName: String(c.shortName ?? c.abbr ?? ''),
          titles: Number(c.titles ?? 0),
          finalsAppearances: Number(c.finalsAppearances ?? c.finals ?? 0),
          wins: Number(c.wins ?? 0),
          isUser: Boolean(c.isUser || (userClubId > 0 && cid === userClubId)),
        };
      });

    const rawLegends = Array.isArray(hist.clubLegends)
      ? hist.clubLegends
      : Array.isArray(leg.clubLegends)
        ? leg.clubLegends
        : [];
    const clubLegends = rawLegends.slice(0, 5).map((p) => ({
      playerId: Number(p.playerId ?? p.id ?? 0),
      name: String(p.name ?? ''),
      role: normalizeRole(p.role),
      seasons: String(p.seasons ?? ''),
      matches: Number(p.matches ?? 0),
      primaryStatText: String(p.primaryStatText ?? ''),
      secondaryStatText: String(p.secondaryStatText ?? ''),
    }));

    const shareCard = {
      supported: canRenderCanvasCard(),
      width: 1200,
      height: 630,
      dataUrl: leg.shareCardDataUrl ? String(leg.shareCardDataUrl) : null,
      generatedAt: leg.shareCardGeneratedAt ? String(leg.shareCardGeneratedAt) : null,
    };

    const canFinishCareer = !leg.careerFinished && Boolean(leg.canFinishCareer ?? (year >= 2026));

    const actions = [
      { type: 'GENERATE_LEGACY_CARD' },
      { type: 'OPEN_ARCHIVE' },
      { type: 'RETURN_HOME' },
    ];
    if (canFinishCareer) {
      actions.push({ type: 'FINISH_CAREER' });
    }

    const dossierIds = new Set();
    if (leadingRunScorer?.playerId > 0) dossierIds.add(leadingRunScorer.playerId);
    if (leadingWicketTaker?.playerId > 0) dossierIds.add(leadingWicketTaker.playerId);
    leagueRecords.forEach((r) => {
      if (r.playerId > 0) dossierIds.add(r.playerId);
    });
    clubLegends.forEach((l) => {
      if (l.playerId > 0) dossierIds.add(l.playerId);
    });
    dossierIds.forEach((playerId) => actions.push({ type: 'OPEN_PLAYER_DOSSIER', playerId }));

    return {
      year,
      clubName: String(state.userClub?.name ?? leg.clubName ?? 'Your Club'),
      clubShortName: String(state.userClub?.shortName ?? leg.clubShortName ?? 'GCC'),
      verdict,
      leadingRunScorer,
      leadingWicketTaker,
      leagueRecords,
      clubHonours,
      clubLegends,
      shareCard,
      canFinishCareer,
      actions,
    };
  }

  function dispatchCareerLegacyAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Career Legacy action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildCareerLegacyViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'OPEN_PLAYER_DOSSIER') return a.playerId === action.playerId;
      return true;
    });

    if (!allowed) {
      throw new Error(`Illegal Career Legacy action ${action.type}`);
    }

    if (typeof engineOverride?.applyCareerLegacyAction === 'function') {
      engineOverride.applyCareerLegacyAction(action);
      return { ok: true };
    }

    state.legacy = state.legacy || {};
    switch (action.type) {
      case 'GENERATE_LEGACY_CARD': {
        let dataUrl = null;
        if (typeof G?.generateLegacyCard === 'function') {
          dataUrl = G.generateLegacyCard();
        } else if (typeof window !== 'undefined' && typeof window.legacyShare?.generate === 'function') {
          dataUrl = window.legacyShare.generate(vm);
        } else {
          dataUrl = renderCanvasLegacyCard(vm);
        }
        if (!dataUrl) {
          return { ok: false, error: 'Legacy card generation is not supported in this environment.' };
        }
        state.legacy.shareCardDataUrl = dataUrl;
        state.legacy.shareCardGeneratedAt = new Date().toISOString();
        break;
      }
      case 'OPEN_ARCHIVE':
        if (X?.dispatch) X.dispatch('archive');
        break;
      case 'FINISH_CAREER':
        state.legacy.careerFinished = true;
        state.legacy.canFinishCareer = false;
        if (typeof G?.finishCareer === 'function') G.finishCareer();
        else if (X?.dispatch) X.dispatch('finishCareer');
        break;
      case 'RETURN_HOME':
        if (X?.dispatch) X.dispatch('home');
        break;
      case 'OPEN_PLAYER_DOSSIER':
        if (X?.dispatch) X.dispatch('player', [action.playerId]);
        break;
      default:
        return { ok: false, error: `Unhandled Career Legacy action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCCareerFinale = {
      buildCareerLegacyViewModel,
      dispatchCareerLegacyAction,
      model: buildCareerLegacyViewModel,
      dispatch: dispatchCareerLegacyAction,
    };
  }
})();
