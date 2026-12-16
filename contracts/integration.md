# Global Champions Cricket: Stitch ↔ Gemini integration contract

## The short version

Stitch is giving you the visual screens. Gemini, together with the existing game code, is responsible for the rules, state, saves and calculations. The two are not meant to share whole pages or independently invent game logic.

The missing piece is a small contract between them:

- The game engine owns the truth.
- The UI receives read-only view-models.
- The UI sends named actions back to the engine.
- The engine emits typed events for score updates, wickets, milestones and screen changes.
- One save adapter owns loading, migration and writing.

Once this boundary exists, a Stitch screen becomes a component inside the game rather than a separate static HTML page.

## What is happening in the current build

The uploaded game is a large single HTML file containing several layers at once:

- legacy imperative runtime code;
- a React runtime;
- game state and screen navigation;
- match and innings calculations;
- save encoding and browser storage;
- version 7–10 save migration;
- visual screens.

The Stitch archive is mainly a visual and layout bundle. Its screens use static HTML, Tailwind configuration, embedded styles and hardcoded example content. They look like the intended game, but they do not yet know how to read the live career state.

This creates the apparent conflict:

- Stitch designs a screen as if its data already exists.
- Gemini builds or repairs the data and rules without knowing the exact props that the screen expects.
- The current monolith allows both sides to reach into shared variables, so it is difficult to tell which layer is authoritative.

The correction is to stop passing whole screens between tools. Pass a contract instead.

## Ownership rules

### Gemini and the game engine own

The engine or domain layer must remain the only owner of:

- innings totals, overs and legal-ball counting;
- batter and bowler statistics;
- strike rotation;
- wickets and dismissal rules;
- chase targets and match completion;
- fixtures, results, standings and finals qualification;
- draft order and squad eligibility;
- injuries, retirements, trades and season progression;
- commentary input facts and match-event classification;
- save encoding, browser storage and save migration;
- validation of actions and rejection of invalid actions.

The canonical delivery ledger is the source of truth for ball-by-ball score calculations. The v7–v10 migration module is the source of truth for upgrading old saves. The Stitch UI must never calculate a score again from displayed text.

### Stitch and the UI layer own

The UI layer owns:

- layout, typography, colours and responsive behaviour;
- rendering the supplied view-models;
- showing loading, empty, error and confirmation states;
- accessibility labels and 44px touch targets;
- visual atmosphere, club theming and moment banners;
- dispatching user intent as named actions;
- subscribing to typed events for visual effects and written commentary.

The UI may format values for display. For example, it may render `legalBalls: 37` as `6.1 overs`. It must not decide that 37 balls means 6.1 overs in one screen and 6.2 in another. Prefer receiving already formatted display values from a view-model when the formatting is part of the product language.

## The shared contract

The contract has four parts:

1. `AppState`: authoritative domain state held by the engine.
2. `ViewModel`: screen-specific read-only data prepared for the UI.
3. `GameAction`: the only commands the UI can send.
4. `MatchEvent`: facts emitted by the engine after state changes.

A practical TypeScript shape is below. It is a boundary description, not a requirement to convert the entire project to TypeScript immediately.

```ts
type ScreenId =
  | 'title'
  | 'clubChoice'
  | 'signings'
  | 'draft'
  | 'playingXI'
  | 'hub'
  | 'preMatch'
  | 'liveMatch'
  | 'result'
  | 'finals'
  | 'seasonReview'
  | 'offseason'
  | 'legacy';

type PlayerId = string | number;
type ClubId = string;

type GameAction =
  | { type: 'START_NEW_CAREER' }
  | { type: 'RESUME_CAREER' }
  | { type: 'CHOOSE_CLUB'; clubId: ClubId }
  | { type: 'SIGN_PLAYER'; playerId: PlayerId }
  | { type: 'DECLINE_SIGNING'; playerId: PlayerId }
  | { type: 'SET_DRAFT_ORDER'; order: PlayerId[] }
  | { type: 'DRAFT_PLAYER'; playerId: PlayerId }
  | { type: 'SET_PLAYING_XI'; playerIds: PlayerId[] }
  | { type: 'SET_BATTING_ORDER'; playerIds: PlayerId[] }
  | { type: 'SET_CAPTAIN'; playerId: PlayerId }
  | { type: 'SET_KEEPER'; playerId: PlayerId }
  | { type: 'PLAY_FIXTURE'; fixtureId: string }
  | { type: 'SIMULATE_NEXT_DELIVERY' }
  | { type: 'SIMULATE_MATCH' }
  | { type: 'OPEN_SCORECARD'; matchId: string }
  | { type: 'ADVANCE_SEASON' }
  | { type: 'ACCEPT_INJURY_COVER'; playerId: PlayerId }
  | { type: 'REJECT_INJURY_COVER' }
  | { type: 'CONFIRM_TRADE'; tradeId: string }
  | { type: 'SKIP_MOMENT' }
  | { type: 'SET_MOMENT_SPEED'; speed: 1 | 2 | 4 | 8 }
  | { type: 'SET_ATMOSPHERE'; value: 'off' | 'low' | 'full' };

type MatchEvent =
  | { type: 'DELIVERY_APPLIED'; matchId: string; innings: number; deliveryId: string }
  | { type: 'OVER_COMPLETED'; matchId: string; innings: number; over: number }
  | { type: 'FOUR'; matchId: string; batterId: PlayerId; runs: 4 }
  | { type: 'SIX'; matchId: string; batterId: PlayerId; runs: 6 }
  | { type: 'WICKET'; matchId: string; playerOutId: PlayerId; dismissal: string }
  | { type: 'BATTER_MILESTONE'; playerId: PlayerId; milestone: 50 | 100 }
  | { type: 'INNINGS_COMPLETE'; matchId: string; innings: number }
  | { type: 'MATCH_COMPLETE'; matchId: string; winnerClubId: ClubId | null }
  | { type: 'SEASON_COMPLETE'; year: number; championClubId: ClubId };

interface ScreenHost {
  getViewModel(screen: ScreenId): unknown;
  dispatch(action: GameAction): void;
  subscribe(listener: (event: MatchEvent) => void): () => void;
}
```

The important point is that a screen does not call `engine.totalRuns`, `engine.currentPlayer` or `localStorage` directly. It receives a view-model and calls `dispatch`.

## View-models required by the Stitch screens

A view-model is a screen-shaped read-only object. It contains exactly what that screen needs to render.

### Career launcher and title

```ts
interface CareerLauncherViewModel {
  hasSavedCareer: boolean;
  savedCareer?: {
    clubId: ClubId;
    clubName: string;
    crestKey: string;
    year: number;
    recordLine: string;
  };
  teaser: string;
  fanProjectNotice: string;
}
```

Actions: `START_NEW_CAREER` and `RESUME_CAREER`.

The title screen should not inspect the save or decide whether a career exists. The host prepares that answer.

### Club choice

```ts
interface ClubChoiceViewModel {
  clubs: Array<{
    id: ClubId;
    name: string;
    abbreviation: string;
    crestKey: string;
    primaryColour: string;
    inkColour: string;
    ground: {
      name: string;
      city: string;
      pitchCharacter: string;
      boundarySize: string;
      description: string;
    };
    recruitmentBrief: string;
    whyPickThisClub: string;
  }>;
  selectedClubId: ClubId | null;
}
```

Action: `CHOOSE_CLUB`.

Club names, abbreviations, colours and crests must come from one data pack. Stitch should not create a second list of club abbreviations.

### Signings and draft

```ts
interface SigningsViewModel {
  year: number;
  day: number;
  totalDays: number;
  status: 'open' | 'closed';
  headlines: Array<{
    id: string;
    text: string;
    playerId: PlayerId;
    playerName: string;
    role: string;
    rating: number;
    decision: 'Committed' | 'Declined';
  }>;
  biggestNamesIn: PlayerId[];
  biggestNamesMissing: PlayerId[];
  nextAction: { label: string; action: GameAction } | null;
}

interface DraftViewModel {
  year: number;
  currentPick: number;
  totalPicks: number;
  picksUntilUser: number;
  availablePlayers: Array<{
    id: PlayerId;
    name: string;
    role: string;
    rating: number;
    form: string;
    captain: boolean;
    bowlingStyle?: string;
    available: boolean;
  }>;
  squad: PlayerId[];
  balance: {
    batting: number;
    bowling: number;
    keeping: number;
    stillNeeded: string[];
  };
}
```

Actions include `SIGN_PLAYER`, `DECLINE_SIGNING`, `DRAFT_PLAYER` and `SET_DRAFT_ORDER`.

The draft UI may disable a player card when `available` is false. The engine must still validate the action because a stale browser or second tab may send an invalid selection.

### Playing XI

```ts
interface PlayingXIViewModel {
  squad: Array<{
    id: PlayerId;
    name: string;
    role: string;
    rating: number;
    injured: boolean;
    available: boolean;
    captain: boolean;
    keeper: boolean;
  }>;
  selectedXI: PlayerId[];
  battingOrder: PlayerId[];
  balance: {
    batting: number;
    bowling: number;
    keeping: number;
    warnings: string[];
  };
  canLodgeXI: boolean;
}
```

Actions: `SET_PLAYING_XI`, `SET_BATTING_ORDER`, `SET_CAPTAIN`, `SET_KEEPER`.

The UI can show warnings. The engine decides whether the XI is legal and whether it can be lodged.

### Season hub

```ts
interface SeasonHubViewModel {
  year: number;
  round: number;
  totalRounds: number;
  club: {
    id: ClubId;
    name: string;
    abbreviation: string;
    crestKey: string;
    primaryColour: string;
    inkColour: string;
  };
  record: { wins: number; losses: number; ties: number; points: number };
  nextFixture: {
    id: string;
    opponentId: ClubId;
    opponentName: string;
    opponentCrestKey: string;
    groundName: string;
    rivalryTag?: string;
    form: string;
  } | null;
  lastResult: string | null;
  ladder: Array<{
    clubId: ClubId;
    abbreviation: string;
    played: number;
    points: number;
    netRunRate: string;
    position: number;
  }>;
  storyRail: Array<{ id: string; title: string; body: string }>;
}
```

The hub must not calculate the ladder in React or Stitch. It receives the sorted rows from the engine.

### Live match

```ts
interface LiveMatchViewModel {
  matchId: string;
  phase: 'preMatch' | 'toss' | 'innings' | 'complete';
  home: TeamMatchCard;
  away: TeamMatchCard;
  ground: GroundViewModel;
  innings: {
    battingClubId: ClubId;
    bowlingClubId: ClubId;
    score: number;
    wickets: number;
    legalBalls: number;
    overs: string;
    target?: number;
    requiredRuns?: number;
    requiredBalls?: number;
    requiredRate?: string;
    striker: BatterCard;
    nonStriker: BatterCard;
    currentBowler: BowlerCard;
  };
  overHistory: Array<{ over: number; notation: string; runs: number; wickets: number }>;
  worm: Array<{ ball: number; homeRuns: number; awayRuns: number }>;
  commentary: Array<{ id: string; text: string; emphasis: 'normal' | 'latest' }>;
  controls: {
    canSimulateNextDelivery: boolean;
    canSimulateMatch: boolean;
    speed: 1 | 2 | 4 | 8;
  };
}
```

The live screen sends `SIMULATE_NEXT_DELIVERY` or `SIMULATE_MATCH`. It does not apply a delivery itself. The canonical ledger applies the delivery, updates the innings, and emits events.

### Result, finals, offseason and legacy

These screens follow the same rule. Their components receive prepared data.

```ts
interface ResultViewModel {
  matchId: string;
  headline: string;
  winnerClubId: ClubId | null;
  margin: string;
  story: string;
  playerOfTheMatch: { name: string; reason: string } | null;
  homeScorecardLink: string;
  awayScorecardLink: string;
  worm: Array<{ ball: number; homeRuns: number; awayRuns: number }>;
  primaryAction: { label: string; action: GameAction };
}

interface FinalsViewModel {
  qualified: boolean;
  bracket: Array<{
    stage: 'semiFinal' | 'final';
    matchId: string;
    homeClubId: ClubId;
    awayClubId: ClubId;
    winnerClubId: ClubId | null;
  }>;
  roadToFinal: Array<{ clubId: ClubId; text: string }>;
}

interface OffseasonViewModel {
  year: number;
  champion: string;
  retirements: Array<{ playerName: string; summary: string; farewell: string }>;
  tradesRemaining: number;
  departures: Array<{ playerName: string; reason: string }>;
  strengths: string[];
  keyMoments: Array<{ title: string; detail: string }>;
}
```

The finals screen must handle `qualified: false` without throwing. A user outside the top four may reach the screen through a stale dialog or direct call, so the engine and UI both need a neutral guarded state.

## Event flow for live match atmosphere

The engine should emit events after a successful state update. Three UI systems subscribe to the same stream:

- `MomentBanner` decides whether to show a four, six, wicket or milestone banner.
- `StadiumBackdrop` changes the visual tint for powerplay, surge, wicket or result state.
- Commentary selects a pure template from the event and its supplied context.

No component should read the reducer directly. No component should infer a wicket by comparing two screen renders.

Example:

```ts
const unsubscribe = host.subscribe((event) => {
  if (event.type === 'WICKET') momentQueue.add(event);
  if (event.type === 'SIX') momentQueue.add(event);
  stadiumBackdrop.applyEvent(event);
  commentaryFeed.append(commentaryFor(event, currentContext));
});
```

The event stream carries facts. It does not carry UI instructions such as “animate this div from the left”. The UI chooses the presentation.

## Save and load boundary

There should be one save adapter. Neither Stitch screens nor individual React components should call `localStorage` directly.

```ts
interface SaveAdapter {
  load(): Promise<{
    state: AppState;
    warnings: string[];
    migrated: boolean;
  } | null>;
  save(state: AppState): Promise<{
    ok: boolean;
    characterCount: number;
    warning?: string;
  }>;
  clear(): Promise<void>;
}
```

The adapter performs this sequence:

1. Read the stored raw value.
2. Decode it with `GCC8_SAVE_CODEC` when required.
3. Run `GCC_SAVE_MIGRATIONS_V10.migrateStoredCareer`.
4. Validate the resulting version 10 envelope.
5. Hydrate the engine.
6. Save only through the same adapter.

The UI receives a small `SaveStatusViewModel`:

```ts
interface SaveStatusViewModel {
  state: 'idle' | 'saving' | 'saved' | 'loading' | 'error';
  lastSavedAt?: string;
  warning?: string;
  errorMessage?: string;
  storageCharacters?: number;
}
```

The UI can show “Saving…” or a storage warning. It must not decide how to migrate a version 7, 8 or 9 save. Legacy results marked display-only remain display-only and must not silently enter authoritative statistics.

## What to remove from the Stitch screens

When converting a Stitch mockup into a real component, remove or replace:

- hardcoded player lists;
- hardcoded scores and overs;
- hardcoded club abbreviations;
- static “current round” labels;
- direct `localStorage` access;
- direct engine imports from presentational components;
- duplicate crest and colour definitions;
- buttons that only change local mockup state;
- visual claims unsupported by the data, such as bowling style when the player record is blank.

Keep:

- layout structure;
- typography and colour tokens;
- responsive breakpoints;
- component composition;
- empty and loading layouts;
- animation treatment;
- accessibility structure.

Replace each hardcoded value with a prop from the matching view-model.

## Screen conversion pattern

A Stitch page should become a component with three layers:

```tsx
function SeasonHubScreen({ model, onAction }: {
  model: SeasonHubViewModel;
  onAction: (action: GameAction) => void;
}) {
  return (
    <main>
      <ClubHeader club={model.club} />
      <SeasonLine year={model.year} round={model.round} totalRounds={model.totalRounds} />
      <NextFixtureCard fixture={model.nextFixture} />
      <Ladder rows={model.ladder} />
      <StoryRail stories={model.storyRail} />
      <button
        type="button"
        onClick={() => model.nextFixture && onAction({
          type: 'PLAY_FIXTURE',
          fixtureId: model.nextFixture.id
        })}
      >
        Play next fixture
      </button>
    </main>
  );
}
```

The screen does not know how the fixture is simulated. The host decides which model to provide after the action.

```ts
function App() {
  const model = engine.getSeasonHubViewModel();

  return (
    <SeasonHubScreen
      model={model}
      onAction={(action) => engine.dispatch(action)}
    />
  );
}
```

If the current application is not ready for React components everywhere, the same contract can be used with ordinary DOM rendering. The boundary matters more than the framework.

## Recommended build order

### Step 1: Freeze the engine owner

Choose one owner for each concern. Keep the canonical delivery ledger for innings calculations. Keep the migration module for save upgrades. Do not add a second score calculator inside a Stitch page.

### Step 2: Create a host adapter

Add a thin adapter around the current monolithic runtime:

```ts
const gameHost = {
  getViewModel(screen) { /* read engine state and map it */ },
  dispatch(action) { /* validate and route action */ },
  subscribe(listener) { /* subscribe to typed events */ }
};
```

This adapter can initially call existing legacy functions. It gives the UI a stable boundary before the engine is fully extracted.

### Step 3: Convert one screen

Start with the season hub because it has clear read-only data and simple actions. Replace its static Stitch values with `SeasonHubViewModel`. Keep the existing engine and save system unchanged.

Acceptance criteria:

- the hub renders from a seeded career;
- the next fixture comes from the current career;
- the ladder matches engine state;
- the primary button dispatches one named action;
- no hub component reads `localStorage`;
- the screen works at desktop and phone widths.

### Step 4: Convert the live match

Use `LiveMatchViewModel` and `MatchEvent`. Connect the canonical ledger first. Then add commentary, `MomentBanner` and `StadiumBackdrop` as subscribers.

Acceptance criteria:

- score, wickets and overs match the ledger;
- wides and no-balls do not consume legal balls;
- strike changes follow the ledger;
- a wicket produces one typed wicket event;
- the visual banner never changes the score;
- reduced motion still leaves the event understandable.

### Step 5: Convert the surrounding screens

Use the same method for result, finals, offseason, draft, playing XI and title. Replace one screen at a time. Do not rewrite the whole monolith while trying to align the designs.

### Step 6: Add the release checks

Keep the existing test coverage and add UI checks for:

- contrast at desktop and phone widths;
- 44px minimum touch targets;
- accessible names for icon-only buttons;
- no horizontal overflow;
- finals entry outside the top four;
- save size warning above 3 million characters;
- one shared `ClubCrest` across header, scoreboard, result, finals and legacy.

## The division of work between the tools

### Give Gemini this work

- define and implement the state and action contract;
- map current engine state into view-models;
- route actions to the reducer and existing game functions;
- emit typed events after state changes;
- preserve the canonical ledger and migration module;
- create tests for rules, actions, saves and edge cases;
- remove duplicate runtime ownership over time.

### Give Stitch this work

- turn the mockups into reusable components;
- preserve the design tokens, layout and responsive rules;
- accept typed props instead of hardcoded values;
- call `onAction` with named actions;
- render loading, empty, error and disabled states;
- implement accessibility and visual regression fixes;
- subscribe to events only for presentation effects.

### Do not ask Stitch to do this

- simulate a delivery;
- calculate a score;
- decide who is on strike;
- determine standings or finals qualification;
- migrate a save;
- write to browser storage;
- invent missing player or club data.

### Do not ask Gemini to do this inside the domain layer

- redesign a screen while fixing a reducer;
- create a second set of club colours;
- place hardcoded UI copy in the engine;
- make a component reach into unrelated engine internals;
- add fields only because a mockup contains them when the game data cannot support them.

## Copy-paste prompt for Gemini

```text
You are the game-engine and integration owner for Global Champions Cricket.

Use /home/ubuntu/stitch-gemini-integration-contract.md as the binding interface between the engine and the UI.

Keep these owners unchanged:
- canonical delivery ledger: innings totals, legal balls, strike rotation, wickets and scorecards;
- save-migrations-v10: version 7/8/9 to version 10 migration;
- one save adapter: decode, migrate, validate, hydrate and persist;
- one source of truth for clubs, crests, colours, abbreviations and players.

Do not put cricket calculations, save migration or localStorage access in Stitch components.

Implement the smallest next slice:
1. Add or document a host adapter with getViewModel(screen), dispatch(action) and subscribe(listener).
2. Implement SeasonHubViewModel from the existing career state.
3. Route PLAY_FIXTURE through a named GameAction.
4. Add tests proving the hub receives current round, ladder, next fixture and last result from engine state.
5. Do not redesign the UI. Do not hardcode mockup data. Do not create a second reducer.

If an existing field is missing, report the missing field and add it at the adapter or domain boundary. Do not silently invent a different field name.
```

## Copy-paste prompt for Stitch

```text
You are the visual UI owner for Global Champions Cricket.

Use /home/ubuntu/stitch-gemini-integration-contract.md as the binding interface between the UI and the game engine.

Convert the selected Stitch screen from a static mockup into a reusable component.

Rules:
- accept a typed screen view-model as read-only props;
- accept an onAction callback for named GameAction values;
- remove hardcoded scores, players, rounds, standings, club codes and save state;
- do not calculate cricket rules;
- do not read localStorage;
- do not import or call engine internals directly;
- keep the Stitch layout, tokens, responsive behaviour and visual hierarchy;
- provide loading, empty, disabled and error states;
- keep every interactive target at least 44px;
- give icon-only buttons accessible names;
- use the shared ClubCrest, GroundCard, RailPanel and StoryCard components where applicable.

For this screen, list:
1. every view-model field consumed;
2. every GameAction dispatched;
3. every MatchEvent used for visual effects;
4. any visual field the current contract does not provide.

If the mockup asks for data that does not exist, leave a clearly marked empty or unavailable state and report the missing field. Do not invent game data.
```

## Definition of done

The Stitch and Gemini work is aligned when all of these statements are true:

- A screen can be rendered with a fixture object and does not need the full engine to understand its layout.
- The engine can be tested without a browser or visual component.
- Every button dispatches a named action.
- Every displayed score comes from engine state or an engine-produced view-model.
- Every match celebration comes from a typed event.
- Only the save adapter touches storage and migration.
- There is one club data source and one crest component.
- A stale or invalid action is rejected by the engine without crashing the UI.
- The Stitch screen can be replaced without changing the canonical ledger.
- The canonical ledger can be tested without changing the Stitch screen.

That is the practical boundary: Gemini supplies trustworthy state and events; Stitch supplies the presentation that consumes them.
