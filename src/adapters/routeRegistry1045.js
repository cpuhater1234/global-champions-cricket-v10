/* Phase 6 slice 1: route registry as data (single source of truth).
   Route name -> window module global + optional property. Aliases map
   legacy view names onto canonical routes. Consumed by routeBridge1045. */
window.GCC_ROUTE_REGISTRY = Object.freeze({
  aliases: Object.freeze({home:'title',story:'title',leagueDraw:'chooseClub',
    clubs:'chooseClub',recruit:'signingWindow',dynasty:'season'}),
  routes: Object.freeze({
    title:['GCCEarlyScreens','title'],chooseClub:['GCCEarlyScreens','chooseClub'],
    signingWindow:['GCCEarlyScreens','signingWindow'],offseason:['GCCOffseason'],
    draft:['GCCDraft'],season:['GCCSeasonHub'],team:['GCCPlayingXI'],
    match:['GCCLiveMatchday'],result:['GCCMatchResult'],finals:['GCCFinals'],
    legacy:['GCCCareerFinale'],dossier:['GCCPlayerDossier'],
    scorecard:['GCCFullScorecardAdapter'],trade:['GCCTradePreMatch'],
    dialogs:['GCCConfirmationsGuides']})});
Object.values(window.GCC_ROUTE_REGISTRY.routes).forEach(Object.freeze);
