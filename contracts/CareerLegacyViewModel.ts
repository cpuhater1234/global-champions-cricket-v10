export type CareerTierBand =
  | 'Hall of Fame'
  | 'Dynasty Builder'
  | 'Club Legend'
  | 'Seasoned Tactician'
  | 'Journeyman'
  | 'Challenger';

export interface LegacyLeaderHighlight {
  playerId: number;
  name: string;
  clubShortName: string;
  valueText: string;
  subtitle: string;
}

export interface LeagueRecordEntry {
  key: string;
  label: string;
  holderName: string;
  playerId?: number;
  clubShortName: string;
  valueText: string;
  seasonText: string;
}

export interface ClubHonoursEntry {
  rank: number;
  clubId: number;
  clubName: string;
  shortName: string;
  titles: number;
  finalsAppearances: number;
  wins: number;
  isUser: boolean;
}

export interface ClubLegendEntry {
  playerId: number;
  name: string;
  role: 'BAT' | 'WK' | 'AR' | 'BOWL';
  seasons: string;
  matches: number;
  primaryStatText: string;
  secondaryStatText: string;
}

export interface LegacyShareCardState {
  supported: boolean;
  width: 1200;
  height: 630;
  dataUrl: string | null;
  generatedAt: string | null;
}

export interface LegacyVerdictSummary {
  managerScore: number;
  maxScore: 1000;
  tierBand: CareerTierBand | string;
  headline: string;
  narrative: string;
  titlesWon: number;
  seasonsCompleted: number;
  totalSeasons: number;
  overallRecordText: string;
  winPctText: string;
}

export type CareerLegacyAction =
  | { type: 'GENERATE_LEGACY_CARD' }
  | { type: 'OPEN_ARCHIVE' }
  | { type: 'FINISH_CAREER' }
  | { type: 'RETURN_HOME' }
  | { type: 'OPEN_PLAYER_DOSSIER'; playerId: number };

export interface CareerLegacyViewModel {
  year: number;
  clubName: string;
  clubShortName: string;
  verdict: LegacyVerdictSummary;
  leadingRunScorer: LegacyLeaderHighlight | null;
  leadingWicketTaker: LegacyLeaderHighlight | null;
  leagueRecords: LeagueRecordEntry[];
  clubHonours: ClubHonoursEntry[];
  clubLegends: ClubLegendEntry[];
  shareCard: LegacyShareCardState;
  canFinishCareer: boolean;
  actions: CareerLegacyAction[];
}
