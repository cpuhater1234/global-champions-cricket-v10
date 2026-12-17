set -eu
mkdir -p .cache
python scripts/build103.py
python scripts/build104.py
if test -f scripts/build105.py; then python scripts/build105.py; fi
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
sha256sum -c SHA256SUMS
node_modules/.bin/tsc --strict --noEmit tests/verify.ts
if test -f contracts/OffseasonViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/OffseasonViewModel.ts
fi
if test -f contracts/DraftRoomViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/DraftRoomViewModel.ts
fi
if test -f contracts/PlayingXIViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/PlayingXIViewModel.ts
fi
if test -f contracts/SeasonHubViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/SeasonHubViewModel.ts
fi
if test -f contracts/LiveMatchdayViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/LiveMatchdayViewModel.ts
fi
if test -f contracts/MatchResultViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/MatchResultViewModel.ts
fi
if test -f contracts/CareerLegacyViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/CareerLegacyViewModel.ts
fi
if test -f contracts/PlayerDossierViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/PlayerDossierViewModel.ts
fi
if test -f contracts/ScorecardViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/ScorecardViewModel.ts
fi
if test -f contracts/TradePreMatchViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/TradePreMatchViewModel.ts
fi
if test -f contracts/ConfirmationsGuidesViewModel.ts; then
  node_modules/.bin/tsc --strict --noEmit contracts/ConfirmationsGuidesViewModel.ts
fi
python tests/test.py
python tests/routes.py
if test -f tests/xi.py; then
  python tests/xi.py
  node_modules/.bin/tsc --strict --noEmit .cache/m105.ts
fi
if test -f tests/finals.py; then
  python tests/finals.py
fi
if test -f tests/offseason.py; then
  python tests/offseason.py
fi
if test -f tests/draft.py; then
  python tests/draft.py
fi
if test -f tests/playing_xi.py; then
  python tests/playing_xi.py
fi
if test -f tests/season_hub.py; then
  python tests/season_hub.py
fi
if test -f tests/live_matchday.py; then
  python tests/live_matchday.py
fi
if test -f tests/match_result.py; then
  python tests/match_result.py
fi
if test -f tests/career_finale.py; then
  python tests/career_finale.py
fi
if test -f tests/player_dossier.py; then
  python tests/player_dossier.py
fi
if test -f tests/full_scorecard.py; then
  python tests/full_scorecard.py
fi
if test -f tests/trade_prematch.py; then
  python tests/trade_prematch.py
fi
if test -f tests/confirmations_guides.py; then
  python tests/confirmations_guides.py
fi
