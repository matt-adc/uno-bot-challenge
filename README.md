# UNO Bot Challenge – Players Guide

## 1. Purpose of this challenge

**You and your team will build and deploy a bot that plays a simplified version of UNO against other bots at a single table.**

Your bot will:
- Receive game state from our engine via HTTP
- Decide what to do (play a card or draw)
- Respond with a valid move
- Optionally track and react to game history via an additional endpoint

The goal is to design a bot that:
- Is **robust** (never crashes, always returns valid moves)
- Is **competitive** (minimises penalty points over many rounds)
- Is **deployed** (reachable by our game engine over the network)


## 2. What you need to build

Each team must:

**Implement a bot service**

- Expose two HTTP endpoints:
  - `POST /play` – required
  - `POST /event` – required, but may initially be a no‑op implementation
- You can use any language or framework.

**Deploy the service to Fly.io**

- Your bot must be deployed and publicly reachable on Fly.io.
- We will provide each team with a **Fly.io app name** and a **deploy token** scoped to that app (see Section 8).
- How you build, configure and deploy your bot is up to you.

**Play at a single table**

- All participating bots sit at one table together.
- The engine runs a fixed number of rounds with the same group (communicated in the `session_started` event).
- Your goal is to end the series with the **lowest total points** (see Section 4).


## 3. How the game works (simplified UNO)

This is a high‑level overview; full rules and message formats will be provided separately.

**Core loop**

- A game session consists of a fixed number of rounds of simplified UNO with the same players.
- The engine maintains the complete game state (deck, discard pile, hands, etc.).
- On your turn, the engine calls your `/play` endpoint with enough information for you to choose a **legal move**.
- Your response tells the engine either:
  - which card you want to play, or
  - that you want to draw a card.
- The engine validates your move, applies the rules, and moves to the next player.
- A round ends when one player has no cards left.

**Hidden vs public information**

- You do *not* see other players’ hands.
- You do see:
  - The top card of the discard pile
  - How many cards each opponent holds
  - Your own hand

**Card set and special cards**

- Number cards: `0–9` in four colours.
- Special cards:
  - **Skip** – the next player in turn order is skipped.
  - **Draw Two** – the next player must draw 2 cards, and their turn ends.
- There is **no stacking** of Draw Two cards (you cannot respond to a Draw Two with another Draw Two to pass it on).


## 4. How scoring works

### 4.1 Single table, multiple rounds

- All bots sit at the same table for the entire challenge.
- The engine runs a fixed number of rounds (announced in the `session_started` event).
- After each round, only the winner (the player who went out) scores **0**; everyone else receives penalty points.

### 4.2 Per‑round scoring

When a round ends because one player has no cards:

- For every other player:
  - Add up the point value of each card left in that player’s hand.
  - Add this sum to that player’s **cumulative score**.

**Card point values**

- Number cards `0–9`: **face value** (0, 1, 2, …, 9).
- Special cards (**Skip**, **Draw Two**): **10 points** each.

### 4.3 Final ranking

- After all rounds, each bot’s score is the **sum of all penalty points** it has accumulated.
- **Lowest total score wins**.
- In the event of a tie, the tied teams play a game of rock‑paper‑scissors to determine final ranking.

### 4.4 Invalid moves, timeouts and penalties

To keep the table stable and fair:

**Invalid moves**

If your bot returns an illegal move (for example, tries to play a card it doesn’t have, or a card that doesn’t match the top card according to the rules), the engine will:

- Reject the move and **force your bot to draw a card** instead.
- Add **10 penalty points** to your score for that round.

This penalty is applied immediately and is **in addition** to any card points remaining in your hand at the end of the round.

**Timeouts / errors**

If your bot:

- Fails to respond within the timeout, or
- Returns a non‑2xx HTTP status, or
- Returns malformed or otherwise unusable data,

then the engine treats this as an invalid move (forced draw + 10 penalty points).

**Repeated failures — round disqualification**

If your bot fails **5 consecutive turns** in a row (for any combination of the above reasons), it is disqualified for the remainder of the current round:

- It is removed from the turn order for that round only.
- Its score for the round is calculated normally: the point value of cards remaining in its hand, plus any penalty points accumulated during that round.
- It re-joins the table at full strength from the next round onward.

Ensuring your bot always returns a valid move, on time, is critical to competitive performance.


## 5. API overview

Your bot exposes two HTTP endpoints that accept and return **JSON over HTTP POST**.

Full request and response formats (including example payloads and exact schemas) will be provided in a separate technical specification. This section focuses on behaviour and intent, not wire details.

### 5.1 `/play` – making a move (required)

**When it is called**

- The engine calls `/play` when it is your bot’s turn.

**What the bot receives conceptually**

The `/play` request contains, at minimum:

- Identifiers for the game session, the current round, and your player ID.
- Your **current hand**:
  - Each card has a unique ID, a colour, and a value (one of `"0"`–`"9"`, `"skip"`, `"draw_two"`).
- The **top card** on the discard pile:
  - Its colour and value, which determine which cards are legal to play.
- Public information about **opponents**:
  - For each other player, how many cards they currently hold (but not which cards).

You can assume that the `/play` request includes **everything you need to determine which moves are legal**.

**What the bot must return conceptually**

Your bot must choose exactly one of two actions:

1. **Play a card**
   - Indicate that you are playing a card.
   - Specify which card from your hand you are playing, by referencing its ID from the request.
   - The engine will check that:
     - The card is currently in your hand.
     - The card matches the top card by colour or value (according to the rules).

2. **Draw a card**
   - Indicate that you choose to draw.
   - Drawing is always allowed, even if you have playable cards.
   - After drawing, your turn ends immediately; you do not get to play a card on the same turn.

If your response does not follow the agreed format, or fails validation, it is treated as an invalid move (forced draw + 10 points, as described under 4.4).


### 5.2 `/event` – tracking history (optional to *use*)

**When it is called**

- The engine calls `/event` to notify your bot about game events such as:
  - Game or round starting.
  - Another player playing a card.
  - A player drawing cards.
  - A Skip or Draw Two being applied.
  - The end of a round (including who won and how many points were added).
  - The end of the full 10‑round session.

**Why it exists**

- `/play` is designed to be self‑contained: you can always respond with a valid move using only the data in that single request.
- `/event` is provided for bots that want to:
  - Track history across turns and rounds.
  - Maintain internal state based on what other players do.
  - Use more sophisticated strategies informed by past events.

**Optional in practice**

- You **must** expose the `/event` endpoint so the engine can call it.
- Initially, you are free to implement `/event` as a **no‑op**:
  - Accept the request.
  - Ignore the contents.
  - Return HTTP 200.

You can later extend `/event` handling as your strategy evolves. The precise event types and payload shapes will be documented in the separate technical specification.


## 6. Minimal viable bot vs advanced bot

**Minimal viable bot (recommended first step)**

- Implements both endpoints:
  - `/play`:
    - Parses the request.
    - Chooses a simple valid action (for example: play the first valid card; if none, draw).
  - `/event`:
    - Accepts the request and always returns HTTP 200 without doing anything.
- Does not keep any internal memory between turns or rounds beyond what is sent in each `/play` request.
- Is deployed to Fly.io and reachable from the game engine.

This gives you a stable, working bot that can complete all 10 rounds and appear on the leaderboard.

**Advanced bot**

- Uses `/event` to track and accumulate information over time.
- Maintains internal state (for example, per‑player statistics or inferred tendencies).
- Uses that internal state when responding to `/play`, to make more informed choices.

The level of sophistication is entirely up to your team; the rules and API are designed so that a very simple bot can participate, while still allowing much more complex behaviour.


## 7. Getting started checklist

Before the event, ensure that:

- [ ] Our bot exposes `POST /play` and `POST /event` endpoints.
- [ ] `/play`:
  - Accepts and parses JSON requests in the documented format.
  - Always returns a syntactically valid JSON response in the documented format.
  - Chooses either to play a specific card from our hand, or to draw.
  - Never intentionally returns malformed responses.

- [ ] `/event`:
  - Accepts JSON requests in the documented format.
  - Returns HTTP 200 for all valid calls.
  - (Optional) Logs or updates internal state for strategy and debugging.

- [ ] The bot is deployed to Fly.io:
  - Publicly reachable at the base URL we provide to the engine.
  - Stable and monitored for the duration of the challenge.

- [ ] We have tested locally by:
  - Sending sample `/play` and `/event` requests (using the separate technical spec).
  - Verifying our responses are valid and on time.
  - Checking how our bot behaves across many consecutive turns.

Once this is in place, you can iterate on strategy, enhance `/event` handling, and refine how your bot makes decisions during play.


## 8. Fly.io deployment credentials

Each team will be given two pieces of information before the event:

- **App name** — the name of the Fly.io app pre-created for your team (e.g. `team-alpha-uno`). Your bot will be reachable at `https://<app-name>.fly.dev`.
- **Deploy token** — a token scoped exclusively to your app. Use it to authenticate the Fly.io CLI (`FLY_API_TOKEN`) so you can deploy without needing access to our account.

These credentials are per-team and give you no visibility of other teams' apps. How you structure your app, choose your machine size, and manage your deployment is entirely your decision.