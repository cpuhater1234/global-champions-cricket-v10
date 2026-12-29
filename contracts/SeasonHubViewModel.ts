import type { ClubRef, Frozen } from './shared';

export type SeasonHubTab = 'overview' | 'fixtures' | 'standings' | 'statistics' | 'squad-info';

export type StatsScope = 'my-players' | 'league-leaders';

export type SeasonClubRef = ClubRef;

export interface LadderRow {
  position: number;
  club: SeasonClubRef;
  played: number;
  won: number;
  lost: number;
  tied: number;
  noResult: number;
  nrr: string;
  points: number;
  qualified: boolean | null;
}

export interface FixtureRow {
  round: number;
  homeClub: SeasonClubRef;
  awayClub: SeasonClubRef;
  ground: string;
  status: 'completed' | 'next' | 'upcoming';
  resultText: string | null;
  won: boolean | null;
  noResult: boolean;
  abandoned: boolean;
  scoreAvailable: boolean;
  matchId: string | null;
}

export interface LastResultSummary {
  round: number;
  matchTitle: string;
  headline: string;
  scoreAvailable: boolean;
  matchId: string | null;
}

export interface NextMatchBanner {
  round: number;
  opponent: SeasonClubRef;
  homeAway: 'HOME' | 'AWAY';
  ground: string;
  pitchTrait: string;
  weather: string;
  xiReady: boolean;
  xiBlockingReason: string | null;
}

export interface BattingStatRow {
  playerId: number;
  name: string;
  clubShortName: string;
  matches: number;
  innings: number;
  runs: number;
  average: string | null;
  strikeRate: string | null;
  highScore: string;
  // The engine does not persist milestone counts; null means not recorded.
  fifties: number | null;
  hundreds: number | null;
}

export interface BowlingStatRow {
  playerId: number;
  name: string;
  clubShortName: string;
  matches: number;
  overs: string;
  wickets: number;
  economy: string | null;
  average: string | null;
  bestFigures: string;
}

export interface SquadInfoRow {
  playerId: number;
  name: string;
  role: 'BAT' | 'WK' | 'AR' | 'BOWL';
  ovr: number;
  inXI: boolean;
  injured: boolean;
  injuryLabel?: string;
  form?: string;
}

export interface PostSeasonGate {
  isSeasonComplete: boolean;
  qualifiedTopFour: boolean | null;
  xiIssueBlocking: boolean;
  xiBlockingReason: string | null;
  primaryRoute: '@09' | '@10' | '@05' | null;
  primaryLabel: string | null;
}

export type SeasonHubAction =
  | { type: 'SELECT_TAB'; tab: SeasonHubTab }
  | { type: 'SET_STATS_SCOPE'; scope: StatsScope }
  | { type: 'OPEN_EDIT_XI' }
  | { type: 'OPEN_TRADE_DESK' }
  | { type: 'PREPARE_AND_PLAY' }
  | { type: 'ENTER_FINALS' }
  | { type: 'OPEN_SEASON_REVIEW' }
  | { type: 'OPEN_SCORECARD'; matchId: string }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number };

export interface HubBrief {
  nextFixtures: { round: number; opponent: SeasonClubRef; homeAway: 'HOME' | 'AWAY'; ground: string; status: 'next' | 'upcoming' }[];
  lastResults: { round: number; matchTitle: string; headline: string; won: boolean | null; noResult: boolean; abandoned: boolean }[];
  ladderMini: LadderRow[];
  managerBrief: { label: string; text: string }[];
}

export type SeasonHubViewModel = Frozen<{
  hubBrief: HubBrief;
  year: number;
  currentRound: number;
  totalRounds: number;
  activeTab: SeasonHubTab;
  statsScope: StatsScope;
  canEditXI: boolean;
  canOpenTrades: boolean;
  tradesRemaining: number;
  nextMatch: NextMatchBanner | null;
  lastResult: LastResultSummary | null;
  postSeason: PostSeasonGate;
  standings: LadderRow[];
  fixtures: FixtureRow[];
  battingStats: BattingStatRow[];
  bowlingStats: BowlingStatRow[];
  squadInfo: {
    roster: SquadInfoRow[];
    groundName: string;
    pitchProfile: string;
    stories: string[];
  };
  actions: SeasonHubAction[];
}>;
