(function () {
  const HANDBOOK_SECTION_IDS = [
    'how-to-play',
    'how-it-works',
    'breakaway-story',
    'stuff-for-nerds',
  ];

  const DEFAULT_HANDBOOK_SECTIONS = [
    {
      id: 'how-to-play',
      title: 'How to play',
      paragraphs: ['Pick your club, build your Playing XI, and trigger the two-over Power Surge at the right moment.'],
    },
    {
      id: 'how-it-works',
      title: 'How it works',
      paragraphs: ['Ball-by-ball simulation models pitch conditions, player phase splits, matchups, and form.'],
    },
    {
      id: 'breakaway-story',
      title: 'The breakaway story',
      paragraphs: ['Global Champions Cricket unites rival franchises in a high-stakes Twenty20 championship.'],
    },
    {
      id: 'stuff-for-nerds',
      title: 'Stuff for nerds',
      paragraphs: ['Built on deterministic seeded simulation with transparent save migrations.'],
      attribution: {
        label: 'Cricsheet open-data attribution',
        detail: 'Historical Twenty20 match benchmarks informed by open data from Cricsheet.',
        url: 'https://cricsheet.org/',
      },
    },
  ];

  function getState(overrideState) {
    if (overrideState) return overrideState;
    return (typeof window !== 'undefined' && window.GCC?.state) || {};
  }

  function buildConfirmationsGuidesViewModel(overrideState) {
    const state = getState(overrideState);
    const cg = state.confirmationsGuides || {};
    const validTypes = [
      'club-confirm',
      'release-review',
      'final-squad-cut',
      'draw-review',
      'career-choice',
      'trade-review',
      'trade-outcome',
      'save-recovery',
      'handbook',
      'squad-balance',
      'career-snapshot',
    ];
    const dialogType = validTypes.includes(cg.dialogType) ? cg.dialogType : 'handbook';

    let clubConfirm = null;
    if (dialogType === 'club-confirm' && cg.clubConfirm) {
      const c = cg.clubConfirm;
      clubConfirm = {
        clubId: Number(c.clubId ?? 0),
        clubName: String(c.clubName ?? ''),
        shortName: String(c.shortName ?? ''),
        homeGround: String(c.homeGround ?? ''),
        groundRead: String(c.groundRead ?? ''),
        pitchBands: (Array.isArray(c.pitchBands) ? c.pitchBands : []).map((b) => ({
          label: String(b.label ?? ''),
          value: String(b.value ?? ''),
        })),
        summaryText: String(c.summaryText ?? ''),
      };
    }

    let confirmation = null;
    if (
      ['release-review', 'final-squad-cut', 'draw-review', 'trade-review', 'trade-outcome'].includes(dialogType) &&
      cg.confirmation
    ) {
      const cf = cg.confirmation;
      confirmation = {
        title: String(cf.title ?? ''),
        subtitle: String(cf.subtitle ?? ''),
        bodyText: String(cf.bodyText ?? ''),
        highlights: Array.isArray(cf.highlights) ? cf.highlights.map(String) : [],
        confirmLabel: String(cf.confirmLabel ?? 'Confirm'),
        cancelLabel: String(cf.cancelLabel ?? 'Cancel'),
        tone: ['default', 'warning', 'danger', 'success'].includes(cf.tone) ? cf.tone : 'default',
      };
    }

    let careerChoice = null;
    if (dialogType === 'career-choice' && cg.careerChoice) {
      const cc = cg.careerChoice;
      careerChoice = {
        savedClubName: String(cc.savedClubName ?? ''),
        savedSeasonLabel: String(cc.savedSeasonLabel ?? ''),
        savedSummary: String(cc.savedSummary ?? ''),
        continueLabel: String(cc.continueLabel ?? 'Continue Saved'),
        startFreshLabel: String(cc.startFreshLabel ?? 'Start Fresh'),
      };
    }

    let saveRecovery = null;
    if (dialogType === 'save-recovery' && cg.saveRecovery) {
      const sr = cg.saveRecovery;
      saveRecovery = {
        title: String(sr.title ?? 'Save Recovery'),
        reasonText: String(sr.reasonText ?? ''),
        recoverySummary: String(sr.recoverySummary ?? ''),
        ...(sr.clubName ? { clubName: String(sr.clubName) } : {}),
        ...(sr.seasonLabel ? { seasonLabel: String(sr.seasonLabel) } : {}),
        recoverLabel: String(sr.recoverLabel ?? 'Recover Save'),
        resetLabel: String(sr.resetLabel ?? 'Start Fresh'),
      };
    }

    let handbook = null;
    if (dialogType === 'handbook') {
      const hb = cg.handbook || {};
      const sections = (Array.isArray(hb.sections) && hb.sections.length > 0 ? hb.sections : DEFAULT_HANDBOOK_SECTIONS).map(
        (s) => ({
          id: HANDBOOK_SECTION_IDS.includes(s.id) ? s.id : 'how-to-play',
          title: String(s.title ?? ''),
          paragraphs: Array.isArray(s.paragraphs) ? s.paragraphs.map(String) : [],
          ...(s.attribution
            ? {
                attribution: {
                  label: String(s.attribution.label ?? 'Attribution'),
                  detail: String(s.attribution.detail ?? ''),
                  ...(s.attribution.url ? { url: String(s.attribution.url) } : {}),
                },
              }
            : {}),
        })
      );
      const requested = String(hb.activeSection ?? sections[0].id);
      const activeSection = sections.some((s) => s.id === requested) ? requested : sections[0].id;
      handbook = { activeSection, sections };
    }

    let squadBalance = null;
    if (dialogType === 'squad-balance' && cg.squadBalance) {
      const sb = cg.squadBalance;
      squadBalance = {
        clubName: String(sb.clubName ?? ''),
        coverageSummary: String(sb.coverageSummary ?? ''),
        groups: (Array.isArray(sb.groups) ? sb.groups : []).map((g) => ({
          groupName: String(g.groupName ?? ''),
          coverageText: String(g.coverageText ?? ''),
          players: (Array.isArray(g.players) ? g.players : []).map((p) => ({
            ...(p.playerId != null ? { playerId: Number(p.playerId) } : {}),
            name: String(p.name ?? ''),
            role: String(p.role ?? ''),
            ...(p.ovr != null ? { ovr: Number(p.ovr) } : {}),
          })),
        })),
      };
    }

    let careerSnapshot = null;
    if (dialogType === 'career-snapshot' && cg.careerSnapshot) {
      const cs = cg.careerSnapshot;
      careerSnapshot = {
        clubName: String(cs.clubName ?? ''),
        subtitle: String(cs.subtitle ?? ''),
        stats: (Array.isArray(cs.stats) ? cs.stats : []).map((st) => ({
          label: String(st.label ?? ''),
          value: String(st.value ?? ''),
        })),
      };
    }

    const actions = [{ type: 'CLOSE_MODAL' }];
    if (dialogType === 'handbook' && handbook) {
      handbook.sections.forEach((s) => {
        actions.push({ type: 'SELECT_HANDBOOK_SECTION', section: s.id });
      });
    } else if (dialogType === 'career-choice') {
      actions.push({ type: 'CONTINUE_SAVED_CAREER' });
      actions.push({ type: 'START_FRESH_CAREER' });
    } else if (dialogType === 'save-recovery') {
      actions.push({ type: 'RECOVER_SAVE' });
      actions.push({ type: 'RESET_SAVE' });
    } else if (dialogType !== 'squad-balance' && dialogType !== 'career-snapshot') {
      actions.push({ type: 'CONFIRM_DIALOG' });
      actions.push({ type: 'CANCEL_DIALOG' });
    }

    return {
      dialogType,
      clubConfirm,
      confirmation,
      careerChoice,
      saveRecovery,
      handbook,
      squadBalance,
      careerSnapshot,
      actions,
    };
  }

  function dispatchConfirmationsGuidesAction(action, engineOverride) {
    if (!action || typeof action.type !== 'string') {
      return { ok: false, error: 'Invalid Confirmations/Guides action.' };
    }

    const G = engineOverride?.GCC || (typeof window !== 'undefined' ? window.GCC : null);
    const X = engineOverride?.GCC8 || (typeof window !== 'undefined' ? window.GCC8 : null);
    const state = engineOverride?.state || G?.state || {};
    const vm = buildConfirmationsGuidesViewModel(state);

    const allowed = vm.actions.some((a) => {
      if (a.type !== action.type) return false;
      if (action.type === 'SELECT_HANDBOOK_SECTION') return a.section === action.section;
      return true;
    });

    if (!allowed) {
      throw new Error(`Illegal Confirmations/Guides action ${action.type}`);
    }

    if (typeof engineOverride?.applyConfirmationsGuidesAction === 'function') {
      engineOverride.applyConfirmationsGuidesAction(action);
      return { ok: true };
    }

    state.confirmationsGuides = state.confirmationsGuides || {};
    switch (action.type) {
      case 'SELECT_HANDBOOK_SECTION':
        state.confirmationsGuides.handbook = state.confirmationsGuides.handbook || {};
        state.confirmationsGuides.handbook.activeSection = action.section;
        break;
      case 'CONFIRM_DIALOG':
        if (typeof G?.confirmActiveDialog === 'function') G.confirmActiveDialog();
        else if (X?.dispatch) X.dispatch('confirmDialog');
        break;
      case 'CANCEL_DIALOG':
      case 'CLOSE_MODAL':
        if (X?.dispatch) X.dispatch('closeModal');
        break;
      case 'CONTINUE_SAVED_CAREER':
        if (typeof G?.continueCareer === 'function') G.continueCareer();
        else if (X?.dispatch) X.dispatch('continue');
        break;
      case 'START_FRESH_CAREER':
        if (typeof G?.startFreshCareer === 'function') G.startFreshCareer();
        else if (X?.dispatch) X.dispatch('startFresh');
        break;
      case 'RECOVER_SAVE':
        if (typeof G?.recoverSave === 'function') G.recoverSave();
        else if (X?.dispatch) X.dispatch('recoverSave');
        break;
      case 'RESET_SAVE':
        if (typeof G?.resetSave === 'function') G.resetSave();
        else if (X?.dispatch) X.dispatch('resetSave');
        break;
      default:
        return { ok: false, error: `Unhandled Confirmations/Guides action: ${action.type}` };
    }

    if (typeof X?.render === 'function') X.render(true);
    return { ok: true };
  }

  if (typeof window !== 'undefined') {
    window.GCCConfirmationsGuides = {
      buildConfirmationsGuidesViewModel,
      dispatchConfirmationsGuidesAction,
      model: buildConfirmationsGuidesViewModel,
      dispatch: dispatchConfirmationsGuidesAction,
    };
  }
})();
