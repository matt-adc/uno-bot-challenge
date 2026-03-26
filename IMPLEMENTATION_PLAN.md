# UNO Bot Implementation Plan

## Project Overview

This document outlines the implementation plan for building a competitive UNO bot using Python and FastAPI. The bot will play a simplified version of UNO against other bots, with the goal of minimizing penalty points across 10 rounds.

## Technology Stack

- **Language**: Python 3.11+
- **Web Framework**: FastAPI
- **Dependency Management**: uv
- **HTTP Server**: Uvicorn
- **Data Validation**: Pydantic (included with FastAPI)
- **Deployment**: Fly.io (to be configured after pilot phase)

## Project Structure

```
uno-bot-challenge/
├── src/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── models.py            # Pydantic models for requests/responses
│   ├── game_logic.py        # Core game logic and move validation
│   ├── strategy.py          # Bot decision-making strategies
│   └── state.py             # Optional: game state tracking for /event
├── tests/
│   ├── __init__.py
│   ├── test_game_logic.py
│   ├── test_strategy.py
│   └── test_endpoints.py
├── pyproject.toml           # uv project configuration
├── README.md
├── openapi.yaml
├── play_endpoint.md
├── event_endpoint.md
└── IMPLEMENTATION_PLAN.md
```

## Implementation Phases

### Phase 1: Project Setup and Data Models

**Goal**: Initialize the project and define all data structures.

**Tasks**:
1. Initialize uv project with `uv init`
2. Add FastAPI and Uvicorn dependencies
3. Create Pydantic models for:
   - Card types (CardColor, CardValue)
   - Card and HandCard
   - PlayRequest and components (Opponent)
   - PlayResponse (PlayCardAction, DrawAction)
   - Event types (all 8 event schemas)

**Validation**:
- Models correctly parse example payloads from API spec
- Type hints are comprehensive
- All enums match the specification exactly

### Phase 2: Minimal Viable Bot (MVP)

**Goal**: Create a fully functional bot that never crashes and always returns valid moves.

**Components**:

#### 2.1 FastAPI Application (`main.py`)
- Define `/play` endpoint (POST)
- Define `/event` endpoint (POST, no-op initially)
- Add basic error handling to ensure 200 responses
- Add request/response logging for debugging

#### 2.2 Game Logic (`game_logic.py`)
- Function to check if a card is legal to play:
  ```python
  def is_legal_play(hand_card: HandCard, top_card: Card) -> bool:
      # Match by color OR value
      return (hand_card.color == top_card.color or
              hand_card.value == top_card.value)
  ```
- Function to find all legal cards in hand
- Function to validate card exists in hand by ID

#### 2.3 MVP Strategy (`strategy.py`)
Simple but safe strategy:
1. Find all legal cards in hand
2. If any legal cards exist:
   - Prioritize playing high-value cards first (to minimize penalty if round ends)
   - Order: draw_two (10 pts) > skip (10 pts) > 9 > 8 > ... > 0
3. If no legal cards, draw

**Strategy rationale**:
- Always makes valid moves (no penalties)
- Reduces hand value by playing high-value cards first
- Simple and predictable for initial testing

#### 2.4 Testing
- Unit tests for `is_legal_play` with various card combinations
- Unit tests for strategy function with sample hands
- Integration tests for `/play` endpoint with sample requests
- Integration tests for `/event` endpoint (verify 200 response)

**Success Criteria**:
- Bot responds to all `/play` requests within timeout
- Bot never returns invalid moves
- Bot can complete a full 10-round game
- All tests pass

### Phase 3: Enhanced Strategy

**Goal**: Improve competitiveness while maintaining robustness.

**Enhancements**:

#### 3.1 Advanced Card Selection
Consider multiple factors:
1. **Card value** (minimize penalty risk)
2. **Special card effects**:
   - Play "skip" when next opponent has few cards (prevent them from winning)
   - Play "draw_two" strategically (force opponent to draw when they're close to winning)
3. **Color distribution**:
   - Track which colors have been played
   - Prefer playing cards in colors we have fewer of (reduce hand diversity)
4. **Opponent card counts**:
   - Aggressive play when opponent has 1-2 cards
   - More conservative when we're ahead

#### 3.2 Strategic Drawing
Currently MVP always draws when no legal play exists. Consider:
- This is actually optimal - drawing is only choice when no legal cards

### Phase 4: Game State Tracking

**Goal**: Use `/event` endpoint to track game history and inform strategy.

**State to Track** (`state.py`):

#### 4.1 Per-Game State
- Session info (players, total rounds)
- Current round number
- Cumulative scores for all players

#### 4.2 Per-Round State
- Turn order
- Starting card counts
- Cards played by each player (color/value distribution)
- Draw counts per player
- Skip/draw_two usage

#### 4.3 Event Handlers
Implement handler for each event type:
- `session_started`: Initialize game state
- `round_started`: Reset round state, note turn order
- `card_played`: Track opponent card patterns
- `card_drawn`: Track opponent draw patterns
- `player_skipped`: Note special card effects
- `penalty_applied`: Track opponent penalties (indicates weak strategy)
- `round_ended`: Update cumulative scores
- `session_ended`: Log final results

**Storage**:
- In-memory dictionary keyed by `gameId`
- State is ephemeral (resets on bot restart)
- For production, consider Redis or similar

### Phase 5: Advanced Strategy Based on State

**Goal**: Use tracked state to make better decisions.

**Intelligence Enhancements**:

#### 5.1 Opponent Modeling
- Track color preferences per opponent
- Identify weak opponents (high penalty counts)
- Target leading opponents with skip/draw_two

#### 5.2 Position Awareness
- Play more aggressively when behind in score
- Play defensively when ahead (avoid risky penalties)
- Consider position in turn order

#### 5.3 Card Counting (Limited)
- Track which card values/colors have been played
- Estimate probability of opponents having specific cards
- Adjust strategy based on discard pile history

#### 5.4 Win Condition Optimization
When we have few cards:
- Maximize chance of going out (color matching)
- Avoid drawing unless absolutely necessary

When opponent has few cards:
- Use skip/draw_two to prevent their win
- Play defensively

## Testing Strategy

### Unit Tests
- Game logic functions (card legality, finding legal moves)
- Strategy functions (decision making)
- State management (event handling)

### Integration Tests
- Full `/play` request/response cycle
- Full `/event` request/response cycle
- Error handling (malformed requests)

### Simulation Tests
- Simulate full games with sample event sequences
- Verify bot makes consistent decisions
- Test edge cases (empty legal moves, all special cards)

### Load Tests
- Verify response times under timeout limits
- Test concurrent request handling (if engine calls multiple bots in parallel)

## Development Workflow

### Initial Development (Phases 1-2)
1. Set up project with uv
2. Implement models and MVP strategy
3. Test locally with manual requests (curl/Postman)
4. Create simple test harness to simulate game engine calls

### Iteration (Phases 3-5)
1. Implement enhancement
2. Write tests
3. Run simulation games
4. Measure performance (penalty points per game)
5. Iterate based on results

### Pre-Deployment Checklist
- [ ] All tests pass
- [ ] Bot responds to 1000+ consecutive `/play` calls without errors
- [ ] Average response time < 500ms (leave buffer for timeout)
- [ ] Logging is production-ready (structured, not excessive)
- [ ] Health check endpoint available (e.g., GET /)
- [ ] Environment variables configured properly

## Deployment Considerations (Post-Pilot)

### Fly.io Setup
1. Create `fly.toml` configuration
2. Create Dockerfile (or use Fly.io's Python builder)
3. Configure health checks
4. Set up logging/monitoring
5. Deploy using provided token
6. Test deployed endpoint

### Monitoring
- Response time tracking
- Error rate monitoring
- Game result tracking (win rate, average score)
- Alert on repeated failures

## Risk Mitigation

### Invalid Move Protection
- Defensive validation at multiple layers:
  1. Pydantic model validation (request parsing)
  2. Game logic validation (card existence, legality)
  3. Fallback to draw if any uncertainty
- Never throw exceptions from endpoint handlers
- Always return 200 with valid JSON

### Timeout Protection
- Keep strategy computation simple and fast
- Set internal timeout (e.g., 80% of engine timeout)
- If timeout approaching, return safe default (draw)

### State Corruption
- Validate event data before updating state
- Handle missing/out-of-order events gracefully
- State errors should never crash bot
- If state corrupted, fall back to stateless strategy

### Deployment Issues
- Test thoroughly in local environment first
- Have rollback plan (previous working version)
- Monitor first game closely
- Ability to quickly disable advanced features if needed

## Success Metrics

### MVP Success
- Zero crashes during 10-round game
- Zero invalid move penalties
- Completes all 10 rounds
- Appears on leaderboard

### Competitive Success
- Average score in bottom 50% (better than half the bots)
- Fewer than 1 invalid move per 10 games
- Win at least 1 out of 10 rounds

### Advanced Success
- Average score in top 25%
- Win rate above random chance (>25% in 4-player game)
- Consistent performance across multiple games

## Future Enhancements (Beyond Initial Scope)

- Machine learning model trained on game history
- Monte Carlo simulation for move evaluation
- Probability-based card distribution modeling
- Adaptive strategy based on opponent behavior
- Multi-bot testing (play against different strategies)

## Timeline Estimate

- **Phase 1** (Setup & Models): 1-2 hours
- **Phase 2** (MVP Bot): 2-3 hours
- **Phase 3** (Enhanced Strategy): 2-3 hours
- **Phase 4** (State Tracking): 2-3 hours
- **Phase 5** (Advanced Strategy): 3-4 hours
- **Testing & Refinement**: 2-3 hours
- **Deployment Setup**: 1-2 hours

**Total**: 13-20 hours for full implementation

**MVP**: 3-5 hours for functional bot

## Notes

- Start with MVP and iterate - a simple working bot beats a sophisticated broken bot
- Test extensively before adding complexity
- Every feature should have tests
- Prioritize robustness over cleverness
- Log everything during development, tune for production
- The goal is lowest total score, not most wins (consistency matters)
