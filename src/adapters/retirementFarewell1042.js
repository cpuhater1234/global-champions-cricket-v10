(function () {
  'use strict';
  // Retirement farewell (10.42 crash fix). The offseason screen calls
  // buildRetirementFarewell({name, seasons, runs, wickets}); that name
  // was never defined, so Start Offseason crashed whenever the user's
  // club had a retiree. Totals come only from recorded history:
  // dynasty.playerCareer (written by archiveSeason), falling back to
  // summing dynasty.history[].userPlayerStats. No recorded history
  // means no invented numbers: the plain farewell line is used.
  function totalsFor(state, player) {
    const dynasty = (state && state.dynasty) || {};
    const id = player && player.id;
    const career = dynasty.playerCareer && dynasty.playerCareer[id];
    if (career && (career.seasons || career.runs || career.wickets)) {
      return {
        seasons: Number(career.seasons) || 0,
        runs: Number(career.runs) || 0,
        wickets: Number(career.wickets) || 0,
      };
    }
    let seasons = 0, runs = 0, wickets = 0;
    for (const record of dynasty.history || []) {
      const st = record && record.userPlayerStats && record.userPlayerStats[id];
      if (st && (st.matches || st.runs || st.wickets)) {
        seasons += 1;
        runs += Number(st.runs) || 0;
        wickets += Number(st.wickets) || 0;
      }
    }
    return seasons ? { seasons, runs, wickets } : null;
  }

  function forPlayer(state, player) {
    const totals = totalsFor(state, player);
    return {
      id: player && player.id,
      name: String((player && player.name) || ''),
      seasons: totals ? totals.seasons : null,
      runs: totals ? totals.runs : null,
      wickets: totals ? totals.wickets : null,
    };
  }

  function buildRetirementFarewell(retiree) {
    const name = String((retiree && retiree.name) || '');
    const seasons = Number(retiree && retiree.seasons);
    if (!Number.isFinite(seasons) || seasons <= 0) return name + ' retires.';
    const runs = Number(retiree.runs) || 0;
    const wickets = Number(retiree.wickets) || 0;
    return name + ' retires: ' + seasons + (seasons === 1 ? ' season, ' : ' seasons, ')
      + runs + ' runs, ' + wickets + ' wickets.';
  }

  window.GCCRetirementFarewell1042 = { forPlayer, buildRetirementFarewell };
  window.buildRetirementFarewell = buildRetirementFarewell;
})();
