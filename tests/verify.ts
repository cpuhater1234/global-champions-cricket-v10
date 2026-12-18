import type {FullScorecardViewModel} from '../contracts/ScorecardViewModel';

export const sample: FullScorecardViewModel = {
  matchId: '2008/r6/SIX/MI',
  title: 'Sydney Sixers vs Mumbai Indians',
  subtitle: 'Round 6 · T20',
  venue: 'SCG',
  resultHeadline: 'Sydney Sixers won by 7 wickets',
  displayOnly: false,
  summaryOnly: true,
  legacyNotice: null,
  potm: {name: 'Cameron White', reason: '102* (63)', playerId: 25},
  activeInningsNumber: 1,
  innings: [
    {
      inningsNumber: 1,
      teamName: 'Mumbai Indians',
      shortName: 'MI',
      totalRuns: 182,
      wickets: 1,
      oversText: '20.0 overs',
      runRate: '9.10',
      extrasText: '5',
      batting: [],
      bowling: [],
      fallOfWickets: [],
    },
  ],
  superOverRounds: [],
  actions: [
    {type: 'SELECT_INNINGS', inningsNumber: 1},
    {type: 'CLOSE_SCORECARD'},
    {type: 'OPEN_PLAYER_DOSSIER', playerId: 25},
  ],
};

export const archive: FullScorecardViewModel[] = [sample];
