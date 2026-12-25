set -eu
mkdir -p .cache
python scripts/build103.py
python scripts/build104.py
if test -f scripts/build105.py; then python scripts/build105.py; fi
if test -f scripts/release105.py; then python scripts/release105.py; fi
if test -f scripts/build106.py; then python scripts/build106.py; fi
if test -f scripts/build107.py; then python scripts/build107.py; fi
if test -f scripts/build108.py; then python scripts/build108.py; fi
if test -f scripts/build109.py; then python scripts/build109.py; fi
if test -f scripts/build1010.py; then python scripts/build1010.py; fi
if test -f scripts/build1011.py; then python scripts/build1011.py; fi
if test -f scripts/build1012.py; then python scripts/build1012.py; fi
if test -f scripts/build1013.py; then python scripts/build1013.py; fi
if test -f scripts/build1014.py; then python scripts/build1014.py; fi
if test -f scripts/build1015.py; then python scripts/build1015.py; fi
if test -f scripts/build1016.py; then python scripts/build1016.py; fi
if test -f scripts/build1017.py; then python scripts/build1017.py; fi
if test -f scripts/build1018.py; then python scripts/build1018.py; fi
if test -f scripts/build1019.py; then python scripts/build1019.py; fi
if test -f scripts/build1020.py; then python scripts/build1020.py; fi
if test -f scripts/build1021.py; then python scripts/build1021.py; fi
if test -f scripts/build1022.py; then python scripts/build1022.py; fi
if test -f scripts/build1023.py; then python scripts/build1023.py; fi
if test -f scripts/build1024.py; then python scripts/build1024.py; fi
if test -f scripts/build1025.py; then python scripts/build1025.py; fi
if test -f scripts/build1026.py; then python scripts/build1026.py; fi
if test -f scripts/build1027.py; then python scripts/build1027.py; fi
if test -f scripts/build1028.py; then python scripts/build1028.py; fi
if test -f scripts/build1029.py; then python scripts/build1029.py; fi
if test -f scripts/build1030.py; then python scripts/build1030.py; fi
if test -f scripts/build1031.py; then python scripts/build1031.py; fi
if test -f scripts/build1032.py; then python scripts/build1032.py; fi
if test -f scripts/build1033.py; then python scripts/build1033.py; fi
if test -f scripts/build1034.py; then python scripts/build1034.py; fi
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
  contracts/SigningWindowViewModel.ts
do
  if test -f "$c"; then
    node_modules/.bin/tsc --strict --noEmit "$c"
  fi
done
python tests/test.py
python tests/routes.py
if test -f tests/xi.py; then
  python tests/xi.py
  node_modules/.bin/tsc --strict --noEmit .cache/m105.ts
fi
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
  if test -f "$t"; then
    python "$t"
  fi
done

if test -f tests/toast_visible.py; then python tests/toast_visible.py; fi
if test -f tests/rain_shortened.py; then python tests/rain_shortened.py; fi
