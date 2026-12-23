(function () {
  const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ESC[c]);

  const ICONS = {
    up: '<path d="M12 19V5"/><path d="m5 12 7-7 7 7"/>',
    down: '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
    remove: '<path d="M5 12h14"/>',
    swap: '<path d="M7 4 3 8l4 4"/><path d="M3 8h14"/><path d="m17 20 4-4-4-4"/><path d="M21 16H7"/>',
    arrow: '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    check: '<path d="m5 12 5 5L20 7"/>',
    shield: '<path d="M12 3 5 6v6c0 5 7 9 7 9s7-4 7-9V6z"/><path d="m9 12 2 2 4-4"/>',
    bat: '<path d="m5 19 5-5"/><path d="m9 15 7-7 3-3 1 4-4 4-7 7z"/>',
    ball: '<circle cx="12" cy="12" r="8"/><path d="M7 7c4 2 7 5 10 10"/>',
    gloves: '<path d="M7 12V6a2 2 0 0 1 4 0v5"/><path d="M11 11V4a2 2 0 0 1 4 0v7"/><path d="M15 11V6a2 2 0 0 1 4 0v8c0 4-2 7-6 7h-1c-3 0-5-2-6-4l-1-4a2 2 0 0 1 3-2l2 2"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    pin: '<path d="M12 21s7-5.6 7-11a7 7 0 0 0-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  };

  function icon(name, size = 18) {
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${ICONS[name] || ''}</svg>`;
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

  function tagClass(tone) {
    if (tone === 'alert') return 'border-wicket text-wicket';
    if (tone === 'positive') return 'border-secondary text-secondary';
    return 'border-outline text-on-surface-variant';
  }

  function statusTags(row) {
    const tags = [...(row.status || [])].filter((tag) => !row.formLabel || String(tag.text).toUpperCase() !== String(row.formLabel).toUpperCase());
    if (row.outOfRole && !tags.some((tag) => tag.text === 'Out of role')) {
      tags.push({ text: 'Out of role', tone: 'alert' });
    }
    if (!tags.length) return '';
    const tone = tags.some((tag) => tag.tone === 'alert') ? 'alert' : row.formTone === 'negative' ? 'alert' : row.formTone === 'positive' ? 'positive' : 'neutral';
    return `<span class="flex flex-wrap gap-1">${tags.map((tag) => `<span class="gxi-tag ${tagClass(tag.tone === 'alert' ? 'alert' : tone)}">${esc(tag.text)}</span>`).join('')}</span>`;
  }

  function ratingChip(row) {
    const tone = row.ovr >= 82 ? 'text-secondary border-secondary' : 'text-on-surface border-outline';
    return `<span class="gxi-rating ${tone}">OVR ${row.ovr || '–'}</span>`;
  }

  function playerIdentity(row, scope) {
    const key = `${scope}-player-${row.playerId}`;
    const wk = row.isResolvedKeeper
      ? `<span class="gxi-tag gxi-wk" aria-label="Wicketkeeper">WK</span>`
      : '';
    return `<button type="button" class="gxi-identity" ${actionAttrs('OPEN_PLAYER_DOSSIER', [row.playerId], key)}>
      <span class="gxi-name">${esc(row.name)}${wk ? ` ${wk}` : ''}</span>
      <span class="gxi-subline">
        <span class="gxi-meta"><span class="lg:hidden">${esc(row.roleRaw || row.role)} · </span><span class="gxi-desc">${esc(row.roleLabel)} · </span>${row.ovr ? `OVR ${row.ovr}` : 'OVR –'}</span>
        ${row.formLabel ? `<span class="gxi-tag gxi-form-narrow ${tagClass(row.formTone === 'negative' ? 'alert' : row.formTone === 'positive' ? 'positive' : 'neutral')}" data-form-tag="narrow">${esc(row.formLabel)}</span>` : ''}
        ${statusTags(row)}
      </span>
    </button>`;
  }

  function miniStat(label, value) {
    return `<span class="gxi-mini"><span>${esc(label)}</span><strong>${value == null ? '–' : esc(value)}</strong></span>`;
  }

  function pills(vm) {
    const ready = vm.eligibility.canConfirm;
    const keeper = vm.pitchRail.keeperName ? `WK: ${vm.pitchRail.keeperName}` : 'WK: –';
    return `<div class="flex flex-wrap items-center gap-gutter-xs" role="status" aria-live="polite" aria-atomic="true">
      <span class="gxi-pill ${ready ? 'border-secondary text-secondary' : 'border-wicket text-wicket'}">${ready ? 'XI Ready' : 'XI Incomplete'}</span>
      <span class="gxi-pill border-outline text-on-surface-variant">${esc(keeper)}</span>
      <span class="gxi-pill border-outline text-on-surface-variant">${vm.pitchRail.bowlingOptions} Bowling Options</span>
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
    return `<div class="flex flex-wrap items-center justify-between gap-gutter-sm rounded-sm border border-secondary bg-surface-container-low px-gutter-sm py-1" role="status">
      <p class="text-body-md text-on-surface m-0">Choosing who makes way for <strong>${esc(vm.desk.incomingName)}</strong>.</p>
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
      <td class="gxi-cell text-center"><span class="gxi-slot">${String(index + 1).padStart(2, '0')}</span></td>
      <td class="gxi-cell gxi-name-cell min-w-0">${playerIdentity(row, 'xi')}</td>
      <td class="gxi-cell hidden lg:table-cell text-center"><span class="gxi-meta">${esc(row.roleRaw || row.role)}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.age == null ? '–' : row.age}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.bat == null ? '–' : row.bat}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.bowl == null ? '–' : row.bowl}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-stat">${row.fielding == null ? '–' : row.fielding}</span></td>
      <td class="gxi-cell hidden xl:table-cell text-center"><span class="gxi-form ${row.formTone === 'positive' ? 'text-secondary' : row.formTone === 'negative' ? 'text-wicket' : 'text-on-surface-variant'}" data-form-tag="column">${esc(row.formLabel || (row.form == null ? '–' : row.form > 0 ? `+${row.form}` : row.form))}</span></td>
      <td class="gxi-cell text-center"><div class="gxi-actions">${swapping ? third : `${up}${down}${third}`}</div></td>
    </tr>`;
  }

  function xiTable(vm) {
    return `<div class="w-full rounded-md border border-outline bg-surface-container-low overflow-hidden">
      <table class="gxi-table w-full text-left border-collapse">
        <caption class="sr-only">Playing XI batting order and availability</caption>
        <thead>
          <tr class="border-b border-outline bg-surface-container">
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
        <tbody class="divide-y divide-outline-variant tabular-nums">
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

  // Text colours that reach 4.5:1 for whatever club is managed.
  function clubVars(color, ink) {
    const club = toRgb(color);
    const valid = /^#[0-9a-f]{6}$/i.test(ink || '') ? [toRgb(ink)] : [];
    const onClub = [...valid, [255, 255, 255], [0, 0, 0]].find((c) => ratio(c, club) >= 4.5);
    let onPaper = club;
    while (ratio(onPaper, [232, 226, 212]) < 4.5) onPaper = onPaper.map((v) => Math.floor(v * 0.92));
    return `--gxi-club:${color};--gxi-on-club:${toHex(onClub)};--gxi-club-text:${toHex(onPaper)}`;
  }

  function benchRow(row, vm) {
    const bat = row.bat == null ? '–' : row.bat;
    const bwl = row.bowl == null ? '–' : row.bowl;
    return `<div class="gxi-bench-row" data-bench-player-id="${row.playerId}">
      <button type="button" class="gxi-identity min-w-0" ${actionAttrs('OPEN_PLAYER_DOSSIER', [row.playerId], `bench-player-${row.playerId}`)}>
        <span class="gxi-name">${esc(row.name)}</span>
        <span class="gxi-meta">${esc(row.roleRaw || row.role)} · ${row.ovr || '–'}${row.age == null ? '' : ` · ${row.age}y`}${row.formLabel ? ` · ${esc(row.formLabel)}` : ''}</span>
        <span class="gxi-bench-skills" data-bench-skills="bat-bwl">BAT ${bat} · BWL ${bwl}</span>
      </button>
      <div class="shrink-0">${benchAction(row, vm)}</div>
    </div>`;
  }

  function railCard(vm) {
    const rail = vm.pitchRail;
    const toneClass = rail.balanceTone === 'blocker'
      ? 'bg-wicket-surface text-on-wicket-surface border-wicket-border'
      : 'bg-paper-subtle text-on-paper border-paper-deep';
    const problem = vm.desk.problem
      ? `<div class="gxi-callout ${toneClass}" role="alert"><strong class="gxi-callout-title">Selection blocked</strong><p class="m-0">${esc(vm.desk.problem)}</p></div>`
      : '';
    const advisory = !vm.desk.problem && vm.desk.openQuestion
      ? `<div class="gxi-callout bg-paper-subtle text-on-paper border-paper-deep" role="status"><strong class="gxi-callout-title">Keeper advisory</strong><p class="m-0">${esc(vm.desk.openQuestion)}</p></div>`
      : '';
    const hint = vm.eligibility.canConfirm
      ? 'XI is legal. Lodge when you are ready.'
      : (vm.eligibility.blockingReasons[0] || 'Complete the XI to continue.');
    const clubColor = /^#[0-9a-f]{6}$/i.test(vm.club.color || '') ? vm.club.color : '';
    const clubStripe = clubColor
      ? ` style="border-top:4px solid ${esc(clubColor)}"`
      : '';
    return `<article class="gxi-paper bg-paper text-on-paper p-gutter-lg rounded-sm border border-paper-deep flex flex-col gap-gutter-md"${clubStripe}>
      <header class="border-b border-paper-deep pb-gutter-sm">
        <p class="gxi-paper-eyebrow">XI PITCH RAIL</p>
        <h2 class="gxi-paper-title">XI Rating ${rail.xiRating || '–'}</h2>
        <p class="gxi-paper-body">${esc(rail.ground.name)} · ${esc(rail.ground.description)}${rail.conditions && rail.conditions !== rail.ground.description ? ` · ${esc(rail.conditions)}` : ''}</p>
      </header>
      <div class="bg-paper-subtle p-gutter-sm rounded-sm border border-paper-deep flex flex-col gap-1">
        <span class="gxi-paper-eyebrow">${esc(rail.balanceTitle)}</span>
        <p class="gxi-paper-body m-0">${esc(rail.balanceText)}</p>
      </div>
      ${problem}${advisory}
      <div class="flex flex-col gap-gutter-sm">
        <span class="gxi-paper-eyebrow">RESERVES &amp; BENCH (${vm.bench.length})</span>
        <div class="divide-y divide-paper-deep rounded-sm border border-paper-deep bg-paper-subtle">
          ${vm.bench.length ? vm.bench.map((row) => benchRow(row, vm)).join('') : `<p class="gxi-empty p-gutter-sm">All available players are in the XI.</p>`}
        </div>
      </div>
      <footer class="border-t border-paper-deep pt-gutter-md flex flex-col gap-1">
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
    const clubColor = /^#[0-9a-f]{6}$/i.test(vm.club?.color || '') ? vm.club.color : '';
    const shellStyle = clubColor ? ` style="${clubVars(clubColor, vm.club.ink)}"` : '';
    const html = `<div class="gxi-shell flex flex-col gap-gutter-md min-w-0" data-playing-xi data-screen="playing-xi" data-xi-context="${esc(vm.context)}" data-xi-count="${vm.eligibility.selectedCount}" data-season-label="${esc(vm.seasonLabel || '')}"${shellStyle}>
      <header class="flex flex-wrap items-center justify-between gap-gutter-sm border-b border-outline-variant pb-gutter-sm">
        <div class="flex items-center gap-gutter-sm min-w-0">
          <span class="gxi-eyebrow text-primary truncate">${esc(vm.year)} • TEAM SHEET</span>
        </div>
        <div class="flex flex-wrap items-center gap-gutter-xs">
          ${button({ type: 'OPEN_TEAM_ANALYSIS', focusKey: 'team-analysis', label: 'Team Analysis', className: 'gxi-btn gxi-btn-ghost', disabled: vm.desk.swapping })}
          ${button({ type: 'RESET_NATURAL_ORDER', focusKey: 'natural-order', label: 'Natural Order', className: 'gxi-btn gxi-btn-ghost', disabled: vm.desk.swapping || vm.xi.length < 2 })}
        </div>
      </header>
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
        <section class="lg:col-span-8 min-w-0 flex flex-col gap-gutter-sm" aria-labelledby="gxi-title">
          <div class="flex flex-wrap items-end justify-between gap-gutter-sm">
            <div class="flex flex-col gap-1 min-w-0">
              <span class="gxi-eyebrow text-primary tabular-nums">PLAYING XI • ${vm.eligibility.selectedCount} / 11 NAMED</span>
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
