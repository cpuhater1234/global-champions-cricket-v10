function buildRetirementFarewell(player) {
  // player is the retiree object from the offseason roster (has id, name, and optionally seasons/runs/wickets)
  // Use GCC8.playerCareerRecord to get real dynasty history.
  let yearsCount = 0;
  let runsTotal = 0;
  let wicketsTotal = 0;

  if (player && player.id !== undefined) {
    const rec = window.GCC8?.playerCareerRecord?.(player);
    if (rec && rec.years) {
      yearsCount = Array.isArray(rec.years) ? rec.years.length : (rec.years.size || 0);
    }
    if (rec && rec.latest && rec.latest.stats) {
      const s = rec.latest.stats;
      runsTotal = s.runs ?? 0;
      wicketsTotal = s.wickets ?? 0;
    }
    // If years is empty, we show a farewell with no digits (no recorded history).
  }

  const name = player && player.name ? player.name : 'The player';

  // When there is no season history, produce a farewell with no digits.
  if (yearsCount === 0) {
    return `${name} retires.`;
  }

  // Build a readable line with the actual recorded figures.
  const seasonWord = yearsCount === 1 ? 'season' : 'seasons';
  const runWord = runsTotal === 1 ? 'run' : 'runs';
  const wicketWord = wicketsTotal === 1 ? 'wicket' : 'wickets';
  return `${name} retires: ${yearsCount} ${seasonWord}, ${runsTotal} ${runWord}, ${wicketsTotal} ${wicketWord}.`;
}
