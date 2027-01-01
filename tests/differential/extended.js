// Extended scenario (Phase 5): beyond round 14 — finals, offseason
// (retirements/arrivals/draft/cuts), trades/recruitment reads, and a
// second full season. Same pinned entry points as scenario.js; returns
// raw outputs, normalization/comparison happens in extended.py.
async () => {
  const g = GCC, s = () => g.state;
  const tick = () => new Promise(r => setTimeout(r, 1));
  const inn = i => i ? [i.runs ?? i.total ?? null, i.wickets ?? null,
    i.balls ?? null] : null;
  const results = () => s().results.map(r => ({
    home: r.home?.abbr ?? r.home ?? null,
    away: r.away?.abbr ?? r.away ?? null,
    winner: r.winner?.abbr ?? r.winner ?? null,
    homeInnings: inn(r.homeInnings), awayInnings: inn(r.awayInnings),
  }));
  const table = () => Object.values(s().table || {}).map(t => ({
    abbr: t.club?.abbr ?? t.abbr ?? null, pts: t.pts ?? t.points ?? null,
    nrr: t.nrr ?? null, won: t.won ?? t.w ?? null,
    lost: t.lost ?? t.l ?? null,
  })).sort((a, b) => String(a.abbr).localeCompare(String(b.abbr)));
  // Injury can invalidate the XI mid-season (season 2, round 8):
  // reselect, then repair with a feasible XI if still invalid
  // (same pattern as tests/stress_migration_1042.py fixXI).
  const repairXI = () => {
    if (g.selectRecommendedXI) g.selectRecommendedXI();
    if (!window.GCC8?.read?.xiProblem?.()) return;
    const st = s(), byId = id => st.pool.find(p => p.id === id);
    const avail = (st.teams[st.userClub.abbr] || []).map(byId)
      .filter(Boolean)
      .filter(p => !p.dynastyRetired &&
        st.dynasty?.injuries?.[p.id]?.status !== 'OUT');
    const wl = p => GCC_RATINGS.bowlingWorkload(p);
    const picked = [];
    const keeper = avail.filter(p => Number(p.keeping || 0) >= 65)
      .sort((a, b) => (b.overall || 0) - (a.overall || 0))[0];
    if (keeper) picked.push(keeper);
    for (const p of avail.slice().sort((a, b) => wl(b) - wl(a))) {
      if (picked.filter(x => wl(x) > 0).length >= 6) break;
      if (!picked.includes(p) && wl(p) > 0) picked.push(p);
    }
    for (const p of avail.slice()
         .sort((a, b) => (b.overall || 0) - (a.overall || 0))) {
      if (picked.length >= 11) break;
      if (!picked.includes(p)) picked.push(p);
    }
    if (picked.length === 11) {
      st.xi = picked.map(p => p.id); st.battingOrder = [...st.xi];
    }
  };
  const playSeason = () => {
    let calls = 0;
    while (s().results.length < 14 && calls < 40) {
      repairXI();
      g.playNextRound(false, false); calls++;
    }
    return calls;
  };
  const finishFinals = async () => {
    g.proceedPostSeason();
    for (let i = 0; i < 12 && !s().champion; i++) {
      g.simulateFinals(); await tick();
      if (!s().champion && s().finals?.stage !== 'done') {
        try { g.advanceFinals(); } catch (e) { /* stage-gated */ }
      }
    }
    return {
      stage: s().finals?.stage ?? null,
      champion: s().champion?.abbr ?? s().champion ?? null,
      top: (s().finals?.top || []).map(c => c.abbr ?? c),
    };
  };

  g.selectClub(0); g.confirmClub();
  const recruitBefore = JSON.stringify(s().recruit ?? null).length;
  g.skipRecruitment(); g.setupDraft(); g.skipDraftReveal(); g.beginDraft();
  for (let k = 0; k < 16; k++) {
    g.skipToMyPick();
    if (s().pickIndex >= 120) break;
    const p = s().pool.filter(p => p.available && !p.draftedBy &&
      !p.dynastyRetired).sort((a, b) => b.overall - a.overall)[0];
    g.userDraft(p.id);
  }
  g.enterTeamRoom(); g.selectRecommendedXI();
  const xiProblem = window.GCC8?.read?.xiProblem ?
    GCC8.read.xiProblem() : null;
  // Trades/recruitment reads: allowance + deterministic trade values
  // for the XI (no forced trade — roster must stay intact for replay).
  const trade = {
    allowance: window.GCC8?.read?.tradeAllowance ?
      GCC8.read.tradeAllowance() : null,
    cap: window.GCC8?.read?.tradeCap ? GCC8.read.tradeCap() : null,
    values: s().xi.map(id => {
      const p = s().pool.find(x => x.id === id);
      try { return Dynasty.tradeValue(p); } catch (e) { return null; }
    }),
    transactions: (s().dynasty.transactions || []).length,
  };
  g.startSeason();
  const season1 = {
    year: s().year, schedule: s().fullSchedule.length,
    calls: playSeason(), round: s().round,
    position: s().regularSeasonPosition ?? null,
    results: results(), table: table(),
  };
  season1.finals = await finishFinals();

  // Offseason: market -> lottery -> annual draft -> cuts -> ready.
  Dynasty.beginOffseason();
  const phases = [];
  for (let i = 0; i < 30; i++) {
    const off = s().dynasty.offseason;
    if (!off) break;
    phases.push(off.phase);
    if (off.phase === 'market') Dynasty.drawDraftOrder();
    else if (off.phase === 'lottery') Dynasty.startAnnualDraft();
    else if (off.phase === 'draft') {
      for (let j = 0; j < 300 && s().dynasty.offseason?.phase === 'draft';
           j++) {
        Dynasty.runCpuDraftUntilUser();
        if (s().dynasty.offseason?.phase !== 'draft') break;
        const owned = new Set(Object.values(s().teams).flat());
        const cands = (s().pool || []).filter(p => !owned.has(p.id) &&
          !p.dynastyRetired)
          .sort((a, b) => (b.ovr || b.overall || 0) -
            (a.ovr || a.overall || 0));
        let picked = false;
        for (const c of cands.slice(0, 500)) {
          const before = s().teams[s().userClub.abbr].length;
          Dynasty.userAnnualDraft(c.id);
          if (s().teams[s().userClub.abbr].length > before) {
            picked = true; break;
          }
        }
        if (!picked) break;
      }
    } else if (off.phase === 'cuts') Dynasty.finishOffseason();
    else if (off.phase === 'ready') {
      Dynasty.enterTeamRoom(); GCC8.ui.view = 'season'; break;
    } else Dynasty.finishOffseason();
    await tick();
  }
  const offseason = {
    phases,
    year: s().year,
    history: (s().dynasty.history || []).map(h => ({
      year: h.year, champion: h.champion?.abbr ?? h.champion ?? null,
    })),
    retired: s().pool.filter(p => p.dynastyRetired).length,
    roster: s().teams[s().userClub.abbr].length,
    transactions: (s().dynasty.transactions || []).length,
  };

  // Second season (multi-season determinism).
  g.selectRecommendedXI();
  const xi2Problem = window.GCC8?.read?.xiProblem ?
    GCC8.read.xiProblem() : null;
  g.startSeason();
  const season2 = {
    year: s().year, xi: [...s().xi], xiProblem: xi2Problem,
    schedule: s().fullSchedule.length, calls: playSeason(),
    round: s().round, position: s().regularSeasonPosition ?? null,
    results: results(), table: table(),
  };
  season2.finals = await finishFinals();

  return {
    seed: s().seed, club: s().userClub?.abbr ?? null,
    pickIndex: s().pickIndex, xiProblem, recruitBefore, trade,
    season1, offseason, season2,
  };
}
