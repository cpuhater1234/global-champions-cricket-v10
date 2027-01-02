set -eu
mkdir -p .cache
python scripts/build103.py
python scripts/build104.py
python scripts/build105.py
python scripts/release105.py
python scripts/build106.py
python scripts/build107.py
python scripts/build108.py
python scripts/build109.py
python scripts/build1010.py
python scripts/build1011.py
python scripts/build1012.py
python scripts/build1013.py
python scripts/build1014.py
python scripts/build1015.py
python scripts/build1016.py
python scripts/build1017.py
python scripts/build1018.py
python scripts/build1019.py
python scripts/build1020.py
python scripts/build1021.py
python scripts/build1022.py
python scripts/build1023.py
python scripts/build1024.py
python scripts/build1025.py
python scripts/build1026.py
python scripts/build1027.py
python scripts/build1028.py
python scripts/build1029.py
python scripts/build1030.py
python scripts/build1031.py
python scripts/build1032.py
python scripts/build1033.py
python scripts/build1034.py
python scripts/build1035.py
python scripts/build1036.py
python scripts/build1037.py
python scripts/build1038.py
python scripts/build1039.py
python scripts/build1040.py
python scripts/build1041.py
python scripts/build1042.py
python scripts/build1044.py
python scripts/build1045.py
python scripts/build1046.py
python scripts/build1047.py
python scripts/build1048.py
python scripts/build1049.py
python scripts/build1050.py
python scripts/build1051.py
python scripts/build1052.py
python scripts/build1053.py
python scripts/build1054.py
python scripts/build1055.py
sha256sum -c SHA256SUMS
node_modules/.bin/tsc --strict --noEmit tests/verify.ts
for c in \
  contracts/OffseasonViewModel.ts \
  contracts/DraftRoomViewModel.ts \
  contracts/PlayingXIViewModel.ts \
  contracts/SeasonHubViewModel.ts \
  contracts/LiveMatchdayViewModel.ts \
  contracts/MatchResultViewModel.ts \
  contracts/CareerLegacyViewModel.ts \
  contracts/PlayerDossierViewModel.ts \
  contracts/ScorecardViewModel.ts \
  contracts/TradePreMatchViewModel.ts \
  contracts/ConfirmationsGuidesViewModel.ts \
  contracts/TitleViewModel.ts \
  contracts/ChooseClubViewModel.ts \
  contracts/SigningWindowViewModel.ts \
  contracts/FinalsViewModel.ts \
  contracts/GameHost.ts
do
  node_modules/.bin/tsc --strict --noEmit "$c"
done
python tests/test.py
python tests/routes.py
python tests/xi.py
node_modules/.bin/tsc --strict --noEmit .cache/m105.ts
for t in \
  tests/finals.py \
  tests/offseason.py \
  tests/draft.py \
  tests/playing_xi.py \
  tests/playing_xi_1025.py \
  tests/playing_xi_1026.py \
  tests/playing_xi_1027.py \
  tests/playing_xi_1028.py \
  tests/playing_xi_1029.py \
  tests/playing_xi_1030.py \
  tests/season_hub_1030.py \
  tests/shell_1031.py \
  tests/interaction_1032.py \
  tests/engine_1033.py \
  tests/rating_1034.py \
  tests/season_hub.py \
  tests/live_matchday.py \
  tests/match_result.py \
  tests/career_finale.py \
  tests/player_dossier.py \
  tests/full_scorecard.py \
  tests/trade_prematch.py \
  tests/confirmations_guides.py \
  tests/early_screens.py \
  tests/smoke1017.py \
  tests/e2e_1018_loop.py \
  tests/corrupt_save.py
do
  python "$t"
done

python tests/toast_visible.py
python tests/rain_shortened.py
python tests/defects_1035.py releases/playable/GCC-Unified-10.35.html
python tests/defects_1035.py releases/playable/GCC-Unified-10.36.html
python tests/quick_1037.py
python tests/density_1038.py
python tests/secondary_1039.py
python tests/qa_1040.py
python tests/remainders_1041.py
python tests/audit_1042.py
python tests/retirement_farewell_1042.py
python tests/migration_1034_1042.py
python tests/hub_density_1044.py
python tests/phase6_1045.py
python tests/master_gate_1045.py
python tests/phase6_1046.py
python tests/phase6_1047.py
python tests/visual_1048.py
python tests/toast_visible.py releases/playable/GCC-Unified-10.49.html
python tests/visual_1049.py
python tests/visual_1050.py
python tests/finals1051.py
python tests/visual_1052.py
python tests/visual_1053.py
python tests/visual_1055.py
python tests/xi_determinism_1054.py
python tests/xi_jitter_fields_1054.py
python tests/actions_guard.py
python tests/full.py
python tests/keeper_state.py
python tests/keeper_surfaces.py
# stress_migration_1042.py standalone (seed-variable duration)

python tests/matchday_slice.py
python tests/matchday_broadcast.py
python tests/differential/harness.py
python tests/differential/extended.py
python tests/smoke14.py

python tests/broadcast_screens.py
