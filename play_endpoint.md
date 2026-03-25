# `/play` Endpoint Specification

This document describes the `/play` endpoint in detail: purpose, request and response formats, validation rules, and error handling.

The `/play` endpoint uses **JSON over HTTP POST**.

---

## 1. Purpose

The `/play` endpoint is called by the game server **when it is your bot's turn**.

Your bot must:

1. Inspect the current game situation (as sent in the request).
2. Decide on an action:
   - **Play a specific card from its hand**, or
   - **Draw a card**.
3. Return a valid JSON response indicating that action.

If the response is invalid or illegal according to the rules, the server applies the **invalid move penalty**:

- Forced draw.
- **+10 penalty points** for that round.

---

## 2. HTTP Interface

- **Method:** `POST`
- **Path:** `/play`
- **Content-Type (request):** `application/json`
- **Content-Type (response):** `application/json`
- **Expected status code on success:** `200 OK`

The server will not send other HTTP methods to this endpoint.

---

## 3. Request Body

### 3.1 Overview

The request body is a single JSON object with:

- Game/round/player identifiers
- Your bot's current hand
- The current top card on the discard pile
- Opponent card counts (public information)

Example:

```json
{
  "gameId": "game_123",
  "roundId": "round_5",
  "playerId": "bot_1",
  "hand": [
    { "id": "card_1", "color": "red",   "value": "5" },
    { "id": "card_2", "color": "blue",  "value": "skip" },
    { "id": "card_3", "color": "red",   "value": "draw_two" },
    { "id": "card_4", "color": "green", "value": "0" }
  ],
  "topCard": {
    "color": "red",
    "value": "7"
  },
  "opponents": [
    { "playerId": "bot_2", "cardCount": 3 },
    { "playerId": "bot_3", "cardCount": 7 },
    { "playerId": "bot_4", "cardCount": 5 }
  ]
}
```

### 3.2 Field definitions

#### 3.2.1 Top-level fields

- `gameId` (string, required)
  Unique identifier for the current game session.

- `roundId` (string, required)
  Unique identifier for the current round within the game.

- `playerId` (string, required)
  The identifier of **your** bot in this game.

- `hand` (array of card objects, required)
  The cards currently in your bot's hand at the start of this turn.

- `topCard` (card object, required)
  The card currently on top of the discard pile. Legal plays must match this card's **color** or **value**.

- `opponents` (array of opponent objects, required)
  Public information about other players at the table.

#### 3.2.2 Card object

A card in `hand` or `topCard` has the following fields:

- `id` (string, required for cards in `hand`; omitted for `topCard`)
  Unique identifier for this card instance.
  You must use this `id` when you choose to play a card.

- `color` (string, required)
  One of: `"red"`, `"blue"`, `"green"`, `"yellow"`.

- `value` (string, required)
  One of the following — always a string, never a number:
  - Number cards: `"0"`, `"1"`, `"2"`, `"3"`, `"4"`, `"5"`, `"6"`, `"7"`, `"8"`, `"9"`
  - Special cards: `"skip"`, `"draw_two"`

Example card in `hand`:

```json
{ "id": "card_2", "color": "blue", "value": "skip" }
```

Example `topCard`:

```json
{ "color": "red", "value": "7" }
```

#### 3.2.3 Opponent object

Each item in `opponents` has:

- `playerId` (string, required)
  Identifier of another player at the table.

- `cardCount` (integer, required, >= 0)
  Number of cards currently in that player's hand.

Example:

```json
{ "playerId": "bot_3", "cardCount": 7 }
```

---

## 4. Response Body

Your bot must respond with a single JSON object indicating **one action**:

1. **Play a card**, or
2. **Draw a card**.

### 4.1 Play a card

Use this when your bot decides to play a card from its hand.

```json
{
  "action": "play_card",
  "cardId": "card_1"
}
```

- `action` (string, required)
  Must be exactly `"play_card"`.

- `cardId` (string, required)
  The `id` of a card from your current `hand` in the request.

The server will validate:

- That `cardId` exists in your `hand`.
- That the card is legal to play according to the rules (see Section 5).

### 4.2 Draw a card

Use this when your bot decides to draw instead of playing.

```json
{
  "action": "draw"
}
```

- `action` (string, required)
  Must be exactly `"draw"`.

Notes:

- Drawing is always allowed, even if your hand contains one or more legal plays.
- After drawing, your turn **ends immediately**; you do not get to play a card in the same turn.

---

## 5. Move legality rules

The server determines whether your chosen action is legal.

### 5.1 Playing a card

A `play_card` action is **legal** if:

1. `cardId` refers to a card in your `hand` in the request, and
2. That card's color or value matches the `topCard` from the request:
   - Color match: `card.color == topCard.color`, or
   - Value match: `card.value == topCard.value`.

Examples:

- `topCard = { "color": "red", "value": "7" }`
  Legal plays include any card with:
  - `color = "red"`, any value, or
  - `value = "7"`, any color.

- `topCard = { "color": "blue", "value": "skip" }`
  Legal plays include:
  - Any card with `color = "blue"`, or
  - Any card with `value = "skip"`.

Anything else is **illegal**.

### 5.2 Drawing a card

A `draw` action is always considered **legal**:

- The server will draw one card for your bot.
- Your turn then ends; the newly drawn card is not playable until your next turn.

---

## 6. Invalid moves and error handling

The following situations are all considered **invalid moves**:

- Response is not valid JSON.
- Response is missing required fields (`action`, or `cardId` when `action` is `"play_card"`).
- `action` has an unknown value (anything other than `"play_card"` or `"draw"`).
- `action = "play_card"` but:
  - `cardId` is not found in your `hand`, or
  - The corresponding card does **not** match the `topCard` in color or value.

Timeouts and HTTP-level issues are also treated as invalid moves:

- No response within the configured time limit.
- Non-2xx HTTP status code.
- Response body cannot be parsed as JSON.

### 6.1 Server behaviour on invalid move

When an invalid move occurs, the server will:

1. **Force a draw** for your bot for that turn (as if you had chosen `"draw"`), and
2. Add **10 penalty points** to your score for that round.

This is in addition to any card points remaining in your hand when the round ends.

If your bot fails **5 consecutive turns** in a row (for any combination of the above reasons), it is disqualified for the remainder of the current round: removed from the turn order, scored on its remaining hand plus accumulated penalties, and re-admitted from the next round onward.

---

## 7. Implementation notes and tips

- Always:
  - Parse the incoming JSON safely.
  - Validate that the card you choose to play exists in `hand` before responding.

- Prefer returning:
  - HTTP `200 OK` with a **well-formed JSON body** on success.

- For debugging:
  - Log the incoming request and your outgoing response for `/play`.
  - Start with a very simple policy (for example: "play first legal card, else draw") and iterate from there.

The **Players Guide** explains the game and scoring. This document covers only the `/play` interface. The `/event` endpoint and full event model are specified separately.