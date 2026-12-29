(function () {
  const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ESC[c]);

  const ICONS = {
    up: '<path d="M12 19V5"/><path d="m5 12 7-7 7 7"/>',
    down: '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
    remove: '<path d="M5 12h14"/>',
    arrow: '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
  };

  function icon(name, size = 18) {
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linecap="butt" stroke-linejoin="miter" class="gxi-arrow" aria-hidden="true" focusable="false">${ICONS[name] || ''}</svg>`;
  }

  function actionAttrs(type, args, focusKey) {
    const list = Array.isArray(args) ? args : [];
    return `data-action="${esc(type)}" data-args='${esc(JSON.stringify(list))}' data-focus-key="${esc(focusKey)}"`;
  }

  function button(opts) {
    const {
      type, args = [], focusKey, label = '', className = '', disabled = false,
      ariaLabel = '', title = '', iconName = null, iconSize = 18, extra = '',
    } = opts;
    return `<button type="button" class="${className}" ${actionAttrs(type, args, focusKey)}${disabled ? ' disabled aria-disabled="true"' : ''}${ariaLabel ? ` aria-label="${esc(ariaLabel)}"` : ''}${title ? ` title="${esc(title)}"` : ''}${extra}>${iconName ? icon(iconName, iconSize) : ''}${label ? `<span>${esc(label)}</span>` : ''}</button>`;
  }

  // v10.34 rating tiers: same cutoffs as Team Analysis palette (90/80/65).
  // Prefer the engine band when it already names a tier.
  function ratingTier(value, band) {
    if (['elite', 'good', 'fair', 'low'].includes(band)) return band;
    if (value == null || !Number.isFinite(Number(value))) return null;
    const v = Number(value);
    return v >= 90 ? 'elite' : v >= 80 ? 'good' : v >= 65 ? 'fair' : 'low';
  }
  function ovrHtml(row) {
    if (!row.ovr) return 'OVR –';
    const tier = ratingTier(row.ovr, row.rating?.band);
    return tier ? `OVR <span class="gxi-ovr" data-rating-tier="${tier}">${row.ovr}</span>` : `OVR ${row.ovr}`;
  }

  function tagClass(tone) {
    if (tone === 'alert') return 'gxi-tone-alert';
    if (tone === 'positive') return 'gxi-tone-positive';
    return 'gxi-tone-neutral';
  }

  function statusTags(row) {
    const tags = [...(row.status || [])].filter((tag) => !row.formLabel || String(tag.text).toUpperCase() !== String(row.formLabel).toUpperCase());
    if (row.outOfRole && !tags.some((tag) => tag.text === 'Out of role')) {
      tags.push({ text: 'Out of role', tone: 'alert' });
    }
    if (!tags.length) return '';
    return `<span class="flex flex-wrap gap-1">${tags.map((tag) => `<span class="gxi-tag ${tagClass(tag.tone)}">${esc(tag.text)}</span>`).join('')}</span>`;
  }


  function playerIdentity(row, scope) {
    const key = `${scope}-player-${row.playerId}`;
    const wk = row.isResolvedKeeper
      ? `<span class="gxi-tag gxi-wk" aria-label="Wicketkeeper">WK</span>`
      : '';
    return `<button type="button" class="gxi-identity" ${actionAttrs('OPEN_PLAYER_DOSSIER', [row.playerId], key)}>
      <span class="gxi-name">${esc(row.name)}${wk ? ` ${wk}` : ''}</span>
      <span class="gxi-subline">
        <span class="gxi-meta"><span class="lg:hidden">${esc(row.roleRaw || row.role)} · </span><span class="gxi-desc">${esc(row.roleLabel)} · </span>${ovrHtml(row)}</span>
        ${row.formLabel ? `<span class="gxi-tag gxi-form-narrow ${tagClass(row.formTone === 'negative' ? 'alert' : row.formTone === 'positive' ? 'positive' : 'neutral')}" data-form-tag="narrow">${esc(row.formLabel)}</span>` : ''}
        ${statusTags(row)}
      </span>
    </button>`;
  }


  function pills(vm) {
    const ready = vm.eligibility.canConfirm;
    const keeper = vm.pitchRail.keeperName ? `WK: ${vm.pitchRail.keeperName}` : 'WK: –';
    const liveText = `${ready ? 'XI Ready' : 'XI Incomplete'}. ${keeper}. ${vm.pitchRail.bowlingOptions ?? '–'} Bowling Options.`;
    return `<div class="flex flex-wrap items-center gap-gutter-xs"><span class="sr-only" role="status" aria-live="polite" data-xi-live>${esc(liveText)}</span>
      <span class="gxi-pill ${ready ? 'gxi-tone-positive' : 'gxi-tone-alert'}">${ready ? 'XI Ready' : 'XI Incomplete'}</span>
      <span class="gxi-pill gxi-tone-neutral">${esc(keeper)}</span>
      <span class="gxi-pill gxi-tone-neutral">${vm.pitchRail.bowlingOptions ?? '–'} Bowling Options</span>
    </div>`;
  }

  function tableToolbar(vm) {
    const swapping = vm.desk.swapping;
    return `<div class="flex flex-wrap items-center gap-gutter-xs">
      ${button({ type: 'SELECT_RECOMMENDED_XI', focusKey: 'auto-pick', label: 'Auto-Pick XI', className: 'gxi-btn gxi-btn-ghost', disabled: swapping })}
      ${button({ type: 'CLEAR_XI', focusKey: 'clear-xi', label: 'Clear XI', className: 'gxi-btn gxi-btn-ghost', disabled: swapping || !vm.xi.length })}
    </div>`;
  }

  function swapBanner(vm) {
    if (!vm.desk.swapping) return '';
    return `<div class="flex flex-wrap items-center justify-between gap-gutter-sm gxi-banner px-gutter-sm py-1" role="status">
      <p class="gxi-banner-text">Choosing who makes way for <strong>${esc(vm.desk.incomingName)}</strong>.</p>
      ${button({ type: 'CANCEL_SWAP', focusKey: 'banner-cancel-swap', label: 'Cancel Swap', className: 'gxi-btn gxi-btn-secondary' })}
    </div>`;
  }

  function xiRow(row, index, vm) {
    const swapping = vm.desk.swapping;
    const full = vm.xi.length === 11;
    const up = button({
      type: 'MOVE_BATTING_SLOT', args: [row.playerId, 'up'], focusKey: `move-up-${row.playerId}`,
      className: 'gxi-iconbtn', disabled: index === 0, iconName: 'up', ariaLabel: index === 0 ? 'Move up unavailable' : `Move ${row.name} up`,
    });
    const down = button({
      type: 'MOVE_BATTING_SLOT', args: [row.playerId, 'down'], focusKey: `move-down-${row.playerId}`,
      className: 'gxi-iconbtn', disabled: index === vm.xi.length - 1, iconName: 'down', ariaLabel: index === vm.xi.length - 1 ? 'Move down unavailable' : `Move ${row.name} down`,
    });
    const third = swapping
      ? button({
          type: 'REPLACE_XI', args: [row.playerId, vm.pendingSwapIn.playerId], focusKey: `replace-${row.playerId}`,
          label: 'Replace', className: 'gxi-btn gxi-btn-secondary',
        })
      : button({
          type: 'REMOVE_FROM_XI', args: [row.playerId], focusKey: `remove-${row.playerId}`,
          iconName: 'remove', ariaLabel: `Remove ${row.name} from XI`, title: 'Remove from XI',
          className: 'gxi-iconbtn', disabled: !full && vm.xi.length <= 1,
        });
    return `<tr class="gxi-row${row.isSwapOutTarget ? ' gxi-swap-target' : ''}${row.injured ? ' gxi-out' : ''}" data-player-id="${row.playerId}" data-xi-slot="${index + 1}">
      <td class="gxi-cell text-center"><span class="gxi-slot">${String(index + 1)}</span></td>
      <td class="gxi-cell gxi-name-cell min-w-0">${playerIdentity(row, 'xi')}</td>
      <td class="gxi-cell hidden lg:table-cell text-center"><span class="gxi-meta">${esc(row.roleRaw || row.role)}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.age == null ? '–' : row.age}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.bat == null ? '–' : row.bat}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.bowl == null ? '–' : row.bowl}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.fielding == null ? '–' : row.fielding}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-form ${row.formTone === 'positive' ? 'gxi-form-positive' : row.formTone === 'negative' ? 'gxi-form-alert' : 'gxi-form-neutral'}" data-form-tag="column">${esc(row.formLabel || (row.form == null ? '–' : row.form > 0 ? `+${row.form}` : row.form))}</span></td>
      <td class="gxi-cell text-center"><div class="gxi-actions">${swapping ? third : `${up}${down}${third}`}</div></td>
    </tr>`;
  }

  function xiTable(vm) {
    return `<div class="gxi-table-wrap">
      <table class="gxi-table w-full text-left border-collapse">
        <caption class="sr-only">Playing XI batting order and availability</caption>
        <thead>
          <tr class="gxi-thead-row">
            <th scope="col" class="gxi-cell w-8 text-center"><span class="gxi-th">#</span></th>
            <th scope="col" class="gxi-cell"><span class="gxi-th">Player</span></th>
            <th scope="col" class="gxi-cell hidden lg:table-cell w-[64px] text-center"><span class="gxi-th">Role</span></th>
            <th scope="col" class="gxi-cell hidden xl:table-cell w-[44px] text-center"><span class="gxi-th">Age</span></th>
            <th scope="col" class="gxi-cell hidden xl:table-cell w-[44px] text-center"><span class="gxi-th">BAT</span></th>
            <th scope="col" class="gxi-cell hidden xl:table-cell w-[44px] text-center"><span class="gxi-th">BWL</span></th>
            <th scope="col" class="gxi-cell hidden xl:table-cell w-[44px] text-center"><span class="gxi-th">FLD</span></th>
            <th scope="col" class="gxi-cell hidden xl:table-cell w-[112px] text-center"><span class="gxi-th">Form</span></th>
            <th scope="col" class="gxi-cell w-[152px] text-center"><span class="gxi-th">Order</span></th>
          </tr>
        </thead>
        <tbody class="gxi-divide tabular-nums">
          ${vm.xi.length ? vm.xi.map((row, index) => xiRow(row, index, vm)).join('') : `<tr><td class="gxi-cell text-center" colspan="9"><p class="gxi-empty">No players selected. Pick from the bench or use Auto-Pick XI.</p></td></tr>`}
        </tbody>
      </table>
    </div>`;
  }

  function benchAction(row, vm) {
    if (row.coverAvailable) {
      return button({
        type: 'OPEN_INJURY_COVER', args: [row.playerId], focusKey: `cover-${row.playerId}`,
        label: 'Cover', ariaLabel: `Sign injury cover for ${row.name}`, className: 'gxi-btn gxi-btn-secondary',
      });
    }
    if (row.injured) {
      return `<span class="gxi-unavailable">OUT</span>`;
    }
    if (vm.desk.swapping) {
      return button({
        type: 'CANCEL_SWAP', focusKey: `bench-pending-${row.playerId}`,
        label: row.isPendingSwapIn ? 'Chosen' : 'Swap In', className: 'gxi-btn gxi-btn-ghost', disabled: true,
      });
    }
    const full = vm.xi.length >= 11;
    return full
      ? button({ type: 'BEGIN_SWAP', args: [row.playerId], focusKey: `bench-swap-${row.playerId}`, label: 'Swap In', className: 'gxi-btn gxi-btn-secondary' })
      : button({ type: 'ADD_TO_XI', args: [row.playerId], focusKey: `bench-pick-${row.playerId}`, label: 'Select', className: 'gxi-btn gxi-btn-secondary' });
  }

  const lum = (rgb) => rgb.map((v) => v / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((total, v, i) => total + v * [0.2126, 0.7152, 0.0722][i], 0);
  const ratio = (a, b) => (Math.max(lum(a), lum(b)) + 0.05) / (Math.min(lum(a), lum(b)) + 0.05);
  const toRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const toHex = (rgb) => '#' + rgb.map((v) => v.toString(16).padStart(2, '0')).join('');

  // Token-based colour maths (v10.33): surfaces/inks are read from the
  // design tokens at render time, never hard-coded paper/white/black values.
  function tokenRgb(container, name) {
    try {
      const styles = [container, typeof document !== 'undefined' ? document.documentElement : null]
        .filter(Boolean).map((el) => getComputedStyle(el).getPropertyValue(name).trim());
      const hex = styles.find((v) => /^#[0-9a-f]{6}$/i.test(v));
      return hex ? toRgb(hex) : null;
    } catch { return null; }
  }
  function clubVars(container, color, ink) {
    const club = toRgb(color);
    const paper = tokenRgb(container, '--gcc-paper');
    const paperSubtle = tokenRgb(container, '--gcc-paper-subtle');
    const onPaperInk = tokenRgb(container, '--gcc-on-paper');
    const valid = /^#[0-9a-f]{6}$/i.test(ink || '') ? [toRgb(ink)] : [];
    const candidates = [...valid, paper, onPaperInk].filter(Boolean);
    const onClub = candidates.find((c) => ratio(c, club) >= 4.5) || candidates[0] || club;
    let clubText = club;
    if (paperSubtle && onPaperInk) {
      // Darken toward the on-paper ink token until 4.5:1 on paper-subtle.
      for (let i = 0; i < 40 && ratio(clubText, paperSubtle) < 4.5; i += 1) {
        clubText = clubText.map((v, j) => Math.round(v + (onPaperInk[j] - v) * 0.12));
      }
    }
    return `--gcc-club:${color};--gcc-on-club:${toHex(onClub)};--gcc-club-text:${toHex(clubText)}`;
  }
  function presentationColor(vm) {
    const c = vm.club?.presentation?.color;
    return /^#[0-9a-f]{6}$/i.test(c || '') ? c : '';
  }

  function benchRow(row, vm) {
    const bat = row.bat == null ? '–' : row.bat;
    const bwl = row.bowl == null ? '–' : row.bowl;
    return `<div class="gxi-bench-row" data-bench-player-id="${row.playerId}">
      <button type="button" class="gxi-identity min-w-0" ${actionAttrs('OPEN_PLAYER_DOSSIER', [row.playerId], `bench-player-${row.playerId}`)}>
        <span class="gxi-name">${esc(row.name)}</span>
        <span class="gxi-meta">${esc(row.roleRaw || row.role)} · ${row.ovr ? `<span class="gxi-ovr gxi-ovr-paper" data-rating-tier="${ratingTier(row.ovr, row.rating?.band) || 'low'}">${row.ovr}</span>` : '–'}${row.age == null ? '' : ` · ${row.age}y`}${row.formLabel ? ` · ${esc(row.formLabel)}` : ''}</span>
        <span class="gxi-bench-skills" data-bench-skills="bat-bwl">BAT ${bat} · BWL ${bwl}</span>
      </button>
      <div class="shrink-0">${benchAction(row, vm)}</div>
    </div>`;
  }

  function railCard(vm) {
    const rail = vm.pitchRail;
    const toneClass = rail.balanceTone === 'blocker'
      ? 'gxi-callout-blocker'
      : 'gxi-callout-advisory';
    const problem = vm.desk.problem
      ? `<div class="gxi-callout ${toneClass}" role="alert"><strong class="gxi-callout-title">Selection blocked</strong><p class="m-0">${esc(vm.desk.problem)}</p></div>`
      : '';
    const advisory = !vm.desk.problem && vm.desk.openQuestion
      ? `<div class="gxi-callout gxi-callout-advisory" role="status"><strong class="gxi-callout-title">${esc(vm.desk.advisoryTitle || 'Next match')}</strong><p class="m-0">${esc(vm.desk.openQuestion)}</p></div>`
      : '';
    const hint = vm.eligibility.canConfirm
      ? 'XI is legal. Lodge when you are ready.'
      : (vm.eligibility.blockingReasons[0] || 'Complete the XI to continue.');
    const clubColor = presentationColor(vm);
    // Fallback ladder: precomputed 50% club/on-paper mix (no color-mix),
    // then color-mix, then the OKLCH clamp. Raw club colour alone can sit
    // under 4.5:1 on paper (Rajasthan Royals pink ~3.67:1); the mix cannot.
    const mixDark = (hex) => {
      const m = /^#([0-9a-f]{6})$/i.exec(hex || '');
      if (!m) return null;
      const n = parseInt(m[1], 16), dark = [12, 21, 28];
      return '#' + [16, 8, 0].map((sh, i) => Math.round((((n >> sh) & 255) + dark[i]) / 2).toString(16).padStart(2, '0')).join('');
    };
    const stripeFallback = mixDark(clubColor);
    const clubStripe = clubColor && stripeFallback
      ? ` style="border-top:4px solid ${stripeFallback};border-top-color:color-mix(in srgb, ${esc(clubColor)} 50%, var(--gcc-on-paper));border-top-color:oklch(from ${esc(clubColor)} min(l, 0.60) c h)"`
      : ' style="border-top:4px solid var(--gcc-line-600);border-top-color:color-mix(in srgb, var(--gcc-line-600) 50%, var(--gcc-on-paper))"';
    return `<article class="gxi-paper p-gutter-lg flex flex-col gap-gutter-md"${clubStripe}>
      <header class="gxi-paper-head">
        <p class="gxi-paper-eyebrow">MATCH SHEET</p>
        <h2 class="gxi-paper-title">XI Rating ${rail.xiRating ? `<span class="gxi-xi-rating" data-rating-tier="${ratingTier(rail.xiRating, rail.rating?.band) || 'low'}">${rail.xiRating}</span>` : '–'}</h2>
        <p class="gxi-paper-body">${esc(rail.ground?.name || '—')}${rail.ground?.description ? ` · ${esc(rail.ground.description)}` : ''}${rail.conditions && rail.conditions !== rail.ground?.description ? ` · ${esc(rail.conditions)}` : ''}</p>
      </header>
      <div class="gxi-metric-strip" role="list" aria-label="Balance check">
        <div role="listitem"><span>BOWLING</span><strong>${rail.bowlingOptions ?? '–'} opts · ${rail.oversCapacity ?? '–'} ovs</strong></div>
        <div role="listitem"><span>KEEPER</span><strong>${rail.keeperName ? `${esc(rail.keeperName)} +` : esc(rail.keeperLabel || 'No keeper')}</strong></div>
        <div role="listitem"><span>PACE · SPIN · FIELD</span><strong>${rail.paceAttack==null?'–':Math.round(rail.paceAttack)} · ${rail.spinAttack==null?'–':Math.round(rail.spinAttack)} · ${rail.fielding==null?'–':Math.round(rail.fielding)}</strong></div>
      </div>
      ${problem}${advisory}
      <div class="flex flex-col gap-gutter-sm">
        <span class="gxi-paper-eyebrow">RESERVES &amp; BENCH (${vm.bench.length})</span>
        <div class="gxi-bench-list">
          ${vm.bench.length ? vm.bench.map((row) => benchRow(row, vm)).join('') : `<p class="gxi-empty p-gutter-sm">All available players are in the XI.</p>`}
        </div>
      </div>
      <footer class="gxi-paper-foot flex flex-col gap-1">
        ${button({
          type: 'CONFIRM_PLAYING_XI', focusKey: 'confirm-xi', label: vm.eligibility.confirmLabel,
          className: 'gxi-primary w-full', disabled: !vm.eligibility.canConfirm, iconName: 'arrow',
        })}
        <p class="gxi-paper-hint m-0" id="gxi-confirm-hint">${esc(hint)}</p>
      </footer>
    </article>`;
  }

  function renderPlayingXI(container, vm, onAction) {
    if (!container || !vm) return '';
    const clubColor = presentationColor(vm);
    const shellStyle = clubColor ? ` style="${clubVars(container, clubColor, vm.club?.presentation?.ink)}"` : '';
    const html = `<div class="gxi-shell flex flex-col gap-gutter-md min-w-0" data-playing-xi data-screen="playing-xi" data-xi-context="${esc(vm.context)}" data-xi-count="${vm.eligibility.selectedCount}" data-season-label="${esc(vm.seasonLabel || '')}"${shellStyle}>
      <header class="flex flex-wrap items-center gap-gutter-sm gxi-sheet-head" style="justify-content:flex-end">
        <div class="flex flex-wrap items-center gap-gutter-xs">
          ${button({ type: 'OPEN_TEAM_ANALYSIS', focusKey: 'team-analysis', label: 'Team Analysis', className: 'gxi-btn gxi-btn-ghost', disabled: vm.desk.swapping })}
          ${button({ type: 'RESET_NATURAL_ORDER', focusKey: 'natural-order', label: 'Natural Order', className: 'gxi-btn gxi-btn-ghost', disabled: vm.desk.swapping || vm.xi.length < 2 })}
        </div>
      </header>
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
        <section class="lg:col-span-8 min-w-0 flex flex-col gap-gutter-sm" aria-labelledby="gxi-title">
          <div class="flex flex-wrap items-end justify-between gap-gutter-sm">
            <div class="flex flex-col gap-1 min-w-0">
              <span class="gxi-eyebrow gxi-accent-text tabular-nums">PLAYING XI • ${vm.eligibility.selectedCount} / 11 NAMED</span>
              <h1 id="gxi-title" class="gxi-title">${vm.desk.swapping ? `Choose who makes way for ${esc(vm.desk.incomingName)}.` : 'Name your starting XI.'}</h1>
            </div>
            ${pills(vm)}
          </div>
          ${tableToolbar(vm)}
          ${swapBanner(vm)}
          ${xiTable(vm)}
        </section>
        <aside class="lg:col-span-4 min-w-0">
          ${railCard(vm)}
        </aside>
      </div>
    </div>`;
    container.innerHTML = html;
    return html;
  }

  if (typeof window !== 'undefined') {
    window.renderPlayingXI = renderPlayingXI;
  }
})();
