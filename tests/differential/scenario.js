// Scenario: same entry points as tests/full.py. Returns raw outputs;
// normalization happens in normalize.py.
() => {
  const g = GCC, s = g.state;
  g.selectClub(0); g.confirmClub(); g.skipRecruitment();
  g.setupDraft(); g.skipDraftReveal(); g.beginDraft();
  for (let k = 0; k < 16; k++) {
    g.skipToMyPick();
    if (s.pickIndex >= 120) break;
    const p = s.pool.filter(p => p.available && !p.draftedBy && !p.dynastyRetired)
      .sort((a, b) => b.overall - a.overall)[0];
    g.userDraft(p.id);
  }
  g.enterTeamRoom();
  g.selectRecommendedXI();
  const problem = window.GCC8?.read?.xiProblem ? GCC8.read.xiProblem() : null;
  g.startSeason();
  const schedule = s.fullSchedule.length;
  for (let n = 0; n < 14; n++) g.playNextRound(false, false);
  const inn = i => i ? [i.runs ?? i.total ?? null, i.wickets ?? null, i.balls ?? null] : null;
  return {
    seed: s.seed,
    club: s.userClub?.abbr ?? s.club ?? null,
    pickIndex: s.pickIndex,
    xi: [...s.xi],
    xiProblem: problem,
    schedule,
    round: s.round,
    results: s.results.map(r => ({
      home: r.home?.abbr ?? r.home ?? null,
      away: r.away?.abbr ?? r.away ?? null,
      status: r.status ?? null,
      winner: r.winner?.abbr ?? r.winner ?? null,
      homeInnings: inn(r.homeInnings),
      awayInnings: inn(r.awayInnings),
      deliveries: r.homeInnings?.deliveries?.length ?? null,
    })),
    table: Object.values(s.table || {}).map(t => ({
      abbr: t.club?.abbr ?? t.abbr ?? null, pts: t.pts ?? t.points ?? null,
      nrr: t.nrr ?? null, won: t.won ?? t.w ?? null, lost: t.lost ?? t.l ?? null,
    })),
  };
}
