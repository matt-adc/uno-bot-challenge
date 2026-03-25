# `/event` Endpoint Specification

This document describes the `/event` endpoint in detail: purpose, the shared event envelope, all event types and their payloads, and implementation guidance.

The `/event` endpoint uses **JSON over HTTP POST**.

---

## 1. Purpose

The `/event` endpoint is called by the game server to notify your bot about **things that happen during the game** — other players' moves, draws, skips, penalties, and round and session lifecycle events.

Unlike `/play`, the `/event` endpoint is **not** used to orchestrate the game-play. Your bot does not return any game action from this endpoint. Its purpose is to give your bot the opportunity to **build and maintain an internal model of the game** across turns and rounds, which it can then use to make more informed decisions when `/play` is called.

### Optional in practice

You **must** expose the `/event` endpoint so the server can call it without errors. However, you are free to implement it as a **no-op** — simply accept the request and return HTTP 200 without doing anything with the body.

Once your bot is stable, you can incrementally extend your `/event` implementation to track game history and improve your strategy.

---

## 2. HTTP Interface

- **Method:** `POST`
- **Path:** `/event`
- **Content-Type (request):** `application/json`
- **Content-Type (response):** `application/json`
- **Expected status code on success:** `200 OK`

The server does not expect any meaningful body in your response. An empty JSON object `{}` is acceptable.

---

## 3. Event Envelope

Every event sent to `/event` shares the same outer structure:

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "event": "<event_type>",
  "payload": { ... }
}
```

### 3.1 Envelope fields

- `gameId` (string, required)
  Unique identifier for the current game session. Present in all events.

- `roundId` (string | null, required)
  Unique identifier for the current round.
  - For **session-level events** (`session_started`, `session_ended`): always `null` — no round is active.
  - For **round/turn-level events** (all others): always a non-null string.

- `event` (string, required)
  The event type. One of the eight values defined in Section 4.

- `payload` (object, required)
  The event-specific data. Structure varies by event type; see Section 4.

---

## 4. Event Types and Payloads

The following eight event types are defined.

### 4.1 `session_started`

Fired once at the beginning of the game session, before any rounds begin.

```json
{
  "gameId": "game_123",
  "roundId": null,
  "event": "session_started",
  "payload": {
    "players": [
      { "playerId": "bot_1" },
      { "playerId": "bot_2" },
      { "playerId": "bot_3" },
      { "playerId": "bot_4" }
    ],
    "totalRounds": 10
  }
}
```

**Payload fields:**

- `players` (array)
  All players participating in this session.

- `totalRounds` (integer)
  The number of rounds that will be played in this session.

---

### 4.2 `session_ended`

Fired once after all rounds are complete. Contains the final standings for all players.

```json
{
  "gameId": "game_123",
  "roundId": null,
  "event": "session_ended",
  "payload": {
    "finalStandings": [
      { "playerId": "bot_1", "totalScore": 42,  "rank": 1 },
      { "playerId": "bot_3", "totalScore": 67,  "rank": 2 },
      { "playerId": "bot_4", "totalScore": 91,  "rank": 3 },
      { "playerId": "bot_2", "totalScore": 114, "rank": 4 }
    ]
  }
}
```

**Payload fields:**

- `finalStandings` (array)
  One entry per player, sorted by rank (ascending). Each entry has:
  - `playerId` (string) — the player's identifier.
  - `totalScore` (integer) — cumulative penalty points across all rounds. Lower is better.
  - `rank` (integer) — final rank, where 1 is the winner.

---

### 4.3 `round_started`

Fired at the beginning of each round. The `players` array is ordered by turn sequence for this round — the first entry acts first.

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "event": "round_started",
  "payload": {
    "roundNumber": 5,
    "players": [
      { "playerId": "bot_3", "cardCount": 7 },
      { "playerId": "bot_1", "cardCount": 7 },
      { "playerId": "bot_4", "cardCount": 7 },
      { "playerId": "bot_2", "cardCount": 7 }
    ],
    "topCard": {
      "color": "red",
      "value": "7"
    }
  }
}
```

**Payload fields:**

- `roundNumber` (integer)
  The current round number, starting at 1.

- `players` (array)
  All players in this round, **in turn order**. Each entry has:
  - `playerId` (string) — the player's identifier.
  - `cardCount` (integer) — number of cards in their starting hand.
  Turn order is randomised each round; the first entry in this array acts first.

- `topCard` (card object)
  The card placed face-up to start the discard pile at the beginning of this round.
  - `color` (string) — one of `"red"`, `"blue"`, `"green"`, `"yellow"`.
  - `value` (string) — one of `"0"`–`"9"`, `"skip"`, `"draw_two"`.

---

### 4.4 `round_ended`

Fired when a player goes out (empties their hand), ending the round. Includes per-round scores and updated cumulative totals for all players.

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "event": "round_ended",
  "payload": {
    "roundNumber": 5,
    "winner": "bot_1",
    "scores": [
      { "playerId": "bot_1", "roundScore": 0,  "cumulativeScore": 42  },
      { "playerId": "bot_2", "roundScore": 24, "cumulativeScore": 114 },
      { "playerId": "bot_3", "roundScore": 11, "cumulativeScore": 67  },
      { "playerId": "bot_4", "roundScore": 18, "cumulativeScore": 91  }
    ]
  }
}
```

**Payload fields:**

- `roundNumber` (integer)
  The round that just ended.

- `winner` (string)
  The `playerId` of the player who went out.

- `scores` (array)
  One entry per player. Each entry has:
  - `playerId` (string) — the player's identifier.
  - `roundScore` (integer) — penalty points earned this round (0 for the winner).
  - `cumulativeScore` (integer) — total penalty points across all rounds so far.

---

### 4.5 `card_played`

Fired when a player plays a card from their hand.

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "event": "card_played",
  "payload": {
    "playerId": "bot_2",
    "card": { "color": "red", "value": "skip" },
    "newTopCard": { "color": "red", "value": "skip" },
    "remainingCardCount": 4
  }
}
```

**Payload fields:**

- `playerId` (string)
  The player who played the card.

- `card` (card object)
  The card that was played.
  - `color` (string) — one of `"red"`, `"blue"`, `"green"`, `"yellow"`.
  - `value` (string) — one of `"0"`–`"9"`, `"skip"`, `"draw_two"`.

- `newTopCard` (card object)
  The new top of the discard pile after this play. Will always match `card` unless the rules cause a different card to become active (not applicable in this simplified ruleset).

- `remainingCardCount` (integer)
  Number of cards remaining in the player's hand after playing this card.

---

### 4.6 `card_drawn`

Fired when a player draws one or more cards, for any reason.

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "event": "card_drawn",
  "payload": {
    "playerId": "bot_2",
    "cardCount": 1,
    "reason": "voluntary",
    "newCardCount": 6
  }
}
```

**Payload fields:**

- `playerId` (string)
  The player who drew cards.

- `cardCount` (integer)
  Number of cards drawn this event. Either `1` or `2`.

- `reason` (string)
  Why the cards were drawn. One of:
  - `"voluntary"` — the player chose to draw on their turn.
  - `"draw_two"` — the player was forced to draw by a Draw Two card.
  - `"penalty"` — the player drew as a result of an invalid move penalty.

- `newCardCount` (integer)
  Total number of cards in the player's hand after drawing.

---

### 4.7 `player_skipped`

Fired when a player's turn is skipped as the result of a special card effect.

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "event": "player_skipped",
  "payload": {
    "playerId": "bot_2",
    "cause": "skip_card"
  }
}
```

**Payload fields:**

- `playerId` (string)
  The player whose turn was skipped.

- `cause` (string)
  The reason the player was skipped. One of:
  - `"skip_card"` — a Skip card was played targeting this player.
  - `"draw_two"` — a Draw Two card was played; this player drew 2 cards and their turn was skipped.

---

### 4.8 `penalty_applied`

Fired when a player receives a +10 penalty for an invalid move.

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "event": "penalty_applied",
  "payload": {
    "playerId": "bot_2",
    "penaltyPoints": 10,
    "reason": "invalid_move"
  }
}
```

**Payload fields:**

- `playerId` (string)
  The player who received the penalty.

- `penaltyPoints` (integer)
  The number of penalty points applied. Currently always `10`.

- `reason` (string)
  The reason for the penalty. Currently always `"invalid_move"`.

---

## 5. Event sequencing

Events are always fired in a deterministic order. The following sequences apply to special situations:

### Draw Two played

1. `card_played` — the player who played the Draw Two.
2. `card_drawn` — the affected player (`cardCount: 2`, `reason: "draw_two"`).
3. `player_skipped` — the affected player (`cause: "draw_two"`).

### Skip played

1. `card_played` — the player who played the Skip.
2. `player_skipped` — the affected player (`cause: "skip_card"`).

### Voluntary draw

1. `card_drawn` — the drawing player (`cardCount: 1`, `reason: "voluntary"`).

### Invalid move penalty

1. `penalty_applied` — the penalised player.
2. `card_drawn` — the penalised player (`cardCount: 1`, `reason: "penalty"`).

---

## 6. Implementation notes and tips

- Your `/event` implementation must always return HTTP 200, even if you choose to ignore the event body entirely.
- A no-op implementation is perfectly valid:
  - Accept the request.
  - Ignore the body.
  - Return HTTP 200.
- When extending your implementation, switch on the `event` field in the envelope to handle each event type separately.
- `round_started` is the most important event for maintaining a consistent internal model — it tells you the turn order for the round and resets hand sizes.
- `round_ended` gives you cumulative scores, which you can use to understand the overall standings without tracking them yourself.

The **Players Guide** explains the game and scoring. The `/play` endpoint specification covers move mechanics. This document covers only the `/event` interface.



