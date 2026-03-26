# UNO Bot Implementation

This is a Python implementation of a UNO bot for the UNO Bot Challenge. It exposes two HTTP endpoints (`/play` and `/event`) and can be deployed to Fly.io.

## Project Structure

```
bot/
├── main.py              # FastAPI application with /play and /event endpoints
├── game_logic.py        # Card validation and move selection logic
├── test_bot.py          # Test suite with sample requests
├── Dockerfile           # Container configuration for Fly.io
├── fly.toml             # Fly.io deployment configuration
├── requirements.txt     # Python dependencies
└── .dockerignore        # Files to exclude from Docker image
```

## Quick Start (Local Development)

### 1. Set up Python environment

```bash
cd bot
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the bot locally

```bash
python main.py
```

The bot will start on `http://localhost:8080`

### 4. Test the bot (in another terminal)

```bash
# Make sure your venv is still activated
python test_bot.py
```

This will run a suite of tests that validates both endpoints with realistic game scenarios.

## API Endpoints

### POST /play

Makes a move during the game.

**Request:**
```json
{
  "session_id": "session-001",
  "round_number": 1,
  "player_id": "bot-001",
  "hand": [
    {"id": "card-1", "color": "red", "value": "5"},
    {"id": "card-2", "color": "blue", "value": "skip"}
  ],
  "discard_top": {
    "id": "card-0", "color": "red", "value": "3"
  },
  "opponents": [
    {"player_id": "bot-002", "card_count": 5}
  ]
}
```

**Response:**
```json
{
  "action": "play_card",
  "card_id": "card-1"
}
```

Or:
```json
{
  "action": "draw_card",
  "card_id": null
}
```

### POST /event

Receives game events (session started, round started, card played, etc.). Currently implemented as a no-op that returns HTTP 200 for all valid requests.

**Request:**
```json
{
  "session_id": "session-001",
  "event_type": "round_ended",
  "round_number": 1,
  "data": {
    "winner": "bot-003",
    "scores": {"bot-001": 15, "bot-002": 0}
  }
}
```

**Response:**
```json
{
  "status": "ok"
}
```

### GET /health

Health check endpoint. Returns `{"status": "healthy"}`.

### GET /

Root endpoint. Returns API info.

## Bot Strategy

The bot uses a **minimal viable bot** strategy (as recommended in the challenge):

1. **Find playable cards** - cards matching the color or value of the discard top card
2. **If no playable cards exist** - draw a card
3. **If playable cards exist** - choose using this priority:
   - Prefer special cards (Skip, Draw Two) worth 10 points - get rid of them early
   - Otherwise prefer higher-value number cards - these cost more points if left in hand

This strategy is intentionally simple to ensure reliability. You can extend it by:
- Tracking opponent card counts via `/event`
- Maintaining statistics about discarded cards
- Implementing more sophisticated heuristics

## Deployment to Fly.io

### 1. Install Fly.io CLI

```bash
curl -L https://fly.io/install.sh | sh
```

### 2. Update fly.toml

Replace `YOUR_APP_NAME` in `fly.toml` with the app name provided by the challenge organizers.

### 3. Deploy

```bash
# Authenticate using the deploy token provided
export FLY_API_TOKEN="your-deploy-token"

# Build and deploy
flyctl deploy
```

### 4. Verify deployment

```bash
# Get your app URL
flyctl status

# Test the health endpoint
curl https://<your-app-name>.fly.dev/health
```

## Monitoring

After deployment, you can check logs:

```bash
flyctl logs
```

## Docker (Local Testing)

To test the Docker image locally:

```bash
docker build -t uno-bot .
docker run -p 8080:8080 uno-bot
```

Then test at `http://localhost:8080`.

## Extending the Bot

### Adding Event Tracking

Modify the `/event` endpoint in `main.py` to track game state:

```python
@app.post("/event")
async def event(request: EventRequest):
    if request.event_type == "player_played_card":
        # Update your game state
        pass
    return EventResponse(status="ok")
```

### Improving Move Selection

Enhance the `select_move()` function in `game_logic.py` with more sophisticated logic based on:
- Opponent card counts
- Historical card plays
- Round position
- Current score scenarios

## Files Modified/Created

- ✓ `bot/` directory created
- ✓ `main.py` - FastAPI application
- ✓ `game_logic.py` - Move selection logic
- ✓ `test_bot.py` - Test suite
- ✓ `requirements.txt` - Dependencies
- ✓ `Dockerfile` - Container config
- ✓ `fly.toml` - Fly.io config
- ✓ `.dockerignore` - Docker excludes

All code is ready to test locally and deploy to Fly.io.
