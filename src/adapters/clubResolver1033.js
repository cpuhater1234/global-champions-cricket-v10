(function () {
  // v10.33: one club resolver for Season Hub, Matchday/fixtures and Playing XI.
  // Identity is the stable abbreviation key used by teams/table/fixtures.
  // Display names may be renamed by the engine (e.g. Blast names); resolving
  // never mutates the reference or state, and a mutated/unknown abbreviation
  // can still resolve through an exact canonical name/short-name match.
  const HEX = /^#[0-9a-f]{6}$/i;
  const clean = (v) => String(v ?? '').trim();
  const key = (v) => clean(v).toUpperCase();
  const nameKey = (v) => clean(v).toLowerCase().replace(/\s+/g, ' ');

  function catalogue(state) {
    const pools = [
      state?.league,
      state?.clubs,
      typeof window !== 'undefined' ? window.GCC_DATA?.clubs : null,
      state?.userClub ? [state.userClub] : null,
    ];
    const byAbbr = new Map();
    for (const pool of pools) {
      if (!Array.isArray(pool)) continue;
      for (const club of pool) {
        const abbr = key(club?.abbr ?? club?.shortName);
        if (abbr && !byAbbr.has(abbr)) byAbbr.set(abbr, club);
      }
    }
    return [...byAbbr.values()];
  }

  function canonical(state, ref) {
    const clubs = catalogue(state);
    const refAbbr = key(typeof ref === 'string' ? ref : ref?.abbr ?? ref?.shortName ?? ref?.code);
    const refName = nameKey(typeof ref === 'string' ? '' : ref?.name);
    const refShort = nameKey(typeof ref === 'string' ? '' : ref?.shortName);
    return clubs.find((c) => key(c.abbr) === refAbbr)
      || clubs.find((c) => refName && nameKey(c.name) === refName)
      || clubs.find((c) => refShort && (nameKey(c.shortName) === refShort || key(c.abbr) === key(refShort)))
      || null;
  }

  function resolveClub(state, ref) {
    const found = canonical(state, ref);
    const source = found || (ref && typeof ref === 'object' ? ref : {});
    const user = canonical(state, state?.userClub) || state?.userClub || null;
    const abbr = clean(found?.abbr ?? source.abbr ?? source.shortName ?? source.code ?? (typeof ref === 'string' ? ref : ''));
    const color = HEX.test(source.c || '') ? source.c : HEX.test(source.color || '') ? source.color : HEX.test(source.colour || '') ? source.colour : null;
    const accent = HEX.test(source.a || '') ? source.a : HEX.test(source.accent || '') ? source.accent : null;
    const ink = HEX.test(source.t || '') ? source.t : HEX.test(source.ink || '') ? source.ink : null;
    return {
      id: Number(source.id ?? 0),
      abbr,
      name: clean(found?.name ?? source.name),
      shortName: clean(found?.shortName ?? abbr),
      ground: clean(found?.ground ?? source.ground),
      trait: clean(found?.trait ?? source.trait),
      color,
      accent,
      ink,
      isUser: Boolean(abbr && user?.abbr && key(abbr) === key(user.abbr)),
      // Presentation is resolved once here; sheets apply it, they do not
      // re-validate or re-derive club identity/colour from raw state.
      presentation: { color, accent, ink },
    };
  }

  function userClub(state) {
    return resolveClub(state, state?.userClub || null);
  }

  if (typeof window !== 'undefined') {
    window.GCCClubResolver = { resolveClub, userClub, catalogue };
  }
})();
