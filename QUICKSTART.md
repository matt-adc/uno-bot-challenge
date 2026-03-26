# UNO Bot Challenge – Quick Start Guide

This guide gets your bot up and running locally in 5 minutes, then deployed to Fly.io.

## 📋 What You've Got

A complete, working UNO bot implementation with:

```
bot/
├── main.py              ← FastAPI app with /play and /event endpoints
├── game_logic.py        ← Smart card selection logic
├── test_bot.py          ← Test suite (recommended!)
├── game_state_tracker.py ← Optional: advanced strategy features
├── Dockerfile           ← Container configuration
├── fly.toml             ← Fly.io deployment config
├── requirements.txt     ← Python dependencies
└── README.md            ← Full documentation
```

Everything is ready to use. No coding required for the minimal viable bot!

## 🚀 Local Testing (5 minutes)

### 1. Set up Python

```bash
cd bot
python -m venv venv
source venv/bin/activate
# On Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the bot

```bash
python main.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8080
```

### 4. Test in another terminal

```bash
python test_bot.py
```

You should see green checkmarks:
```
✓ Health Check
✓ Play with Playable Cards
✓ Play with No Playable Cards
✓ Play with Special Cards
✓ Event - Session Started
✓ Event - Round Started
✓ Event - Player Played Card
✓ Event - Round Ended

Results: 8 passed, 0 failed
```

✅ **Your bot works!**

## 🚢 Deploy to Fly.io

### 1. Get your credentials

You should have received:
- **App name** (e.g., `team-alpha-uno`)
- **Deploy token** (e.g., `FlyV1...`)

### 2. Install Fly.io CLI

```bash
brew install flyctl  # Mac
# Or: curl -L https://fly.io/install.sh | sh
```

### 3. Update fly.toml

Edit `bot/fly.toml`:
```toml
app = "team-alpha-uno"  # ← Your app name here
```

### 4. Deploy

```bash
export FLY_API_TOKEN="FlyV1..."  # Your token
cd bot
flyctl deploy
```

Wait for deployment to complete. You'll see:
```
✅ Image successfully pushed to registry
✔ App deployed successfully
Visit your newly deployed app at https://team-alpha-uno.fly.dev
```

### 5. Verify

```bash
curl https://team-alpha-uno.fly.dev/health
# Should respond: {"status":"healthy"}
```

✅ **Your bot is deployed!**

## 📖 API Reference

Your bot exposes:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/play` | POST | Make a move (choose card or draw) |
| `/event` | POST | Receive game events |
| `/health` | GET | Health check |
| `/` | GET | API info |

### Example: Making a Move

```bash
curl -X POST https://team-alpha-uno.fly.dev/play \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "s1",
    "round_number": 1,
    "player_id": "bot-001",
    "hand": [
      {"id": "c1", "color": "red", "value": "5"},
      {"id": "c2", "color": "blue", "value": "7"}
    ],
    "discard_top": {"id": "c0", "color": "red", "value": "3"},
    "opponents": [
      {"player_id": "bot-002", "card_count": 5}
    ]
  }'
```

Response:
```json
{
  "action": "play_card",
  "card_id": "c1"
}
```

See [bot/README.md](bot/README.md) for full API details.

## 🧠 Bot Strategy

The bot currently uses a simple but effective strategy:

1. **Find playable cards** (matching color or value)
2. **If none found** → draw a card
3. **If cards available** → prefer:
   - Special cards (Skip, Draw Two) - get these high-value cards off your hand
   - Then high-value number cards - these cost more points later

To improve:
- Edit `game_logic.py` → `select_move()` function
- Use `game_state_tracker.py` to track opponent behavior
- Implement more sophisticated heuristics

See [Advanced Strategy](#-advanced-strategy) below.

## ✅ Pre-Challenge Checklist

Before the competition starts:

- [ ] Bot runs locally: `python main.py`
- [ ] Tests pass: `python test_bot.py`
- [ ] Bot is deployed to Fly.io
- [ ] `/health` endpoint responds
- [ ] `/play` endpoint responds with valid moves
- [ ] `/event` endpoint returns HTTP 200

All green? You're ready! 🎉

## 📈 Advanced Strategy (Optional)

### Using Game State Tracker

To track opponent behavior and make smarter decisions:

1. Uncomment the tracker code in `game_state_tracker.py`
2. Integrate it into `main.py` (instructions included)
3. Query opponent stats when choosing moves

Example:

```python
from game_state_tracker import GameTracker

tracker = GameTracker()

# In /event handler:
if request.event_type == "player_played_card":
    tracker.record_card_played(...)

# In /play handler:
opponent_stats = tracker.get_opponent_stats("bot-002")
favorite_color = opponent_stats["favorite_color"]
# -> Play colors this opponent plays often!
```

See [game_state_tracker.py](bot/game_state_tracker.py) for full API.

### Ideas for Improvement

1. **Card probability**: Track which cards have been played to estimate remaining cards
2. **Opponent modeling**: Play colors/values opponents seem to have less of
3. **Scoring context**: Play differently when ahead vs. behind
4. **Position strategy**: Different play style based on turn order
5. **Endgame tactics**: Aggressive vs. conservative based on round progression

## 🐛 Troubleshooting

### "Connection refused" when testing locally

Make sure the bot is running:
```bash
python main.py
```

It should say `Uvicorn running on http://0.0.0.0:8080`

### "No playable cards" logs but it's returning a card

Check that the card's color AND value are different from the discard top card.

### Deployment fails

1. Check your token: `echo $FLY_API_TOKEN`
2. Check Docker is running: `docker ps`
3. See [DEPLOYMENT.md](DEPLOYMENT.md) troubleshooting section

### App deployed but times out

Check logs:
```bash
flyctl logs
```

If it times out, your bot might be hanging. Make sure:
- No `input()` calls
- No blocking I/O
- All exceptions are caught

### Getting 5xx errors from engine

Return is likely malformed. Check test response format:
```bash
python test_bot.py
```

## 📚 Documentation

- [bot/README.md](bot/README.md) - Full technical docs
- [DEPLOYMENT.md](DEPLOYMENT.md) - Fly.io deployment guide
- [README.md](README.md) - Challenge rules and overview

## 🎯 Next Steps

1. ✅ Run locally and test
2. ✅ Deploy to Fly.io
3. 🔄 Improve strategy using game state tracker
4. 🏆 Compete!

## 💡 Quick Tips

- **Always test locally first** before deploying
- **Keep your endpoint responses fast** - latency is penalized
- **Never crash** - always catch exceptions and return valid moves
- **Start simple** - the minimal bot works; enhance from there
- **Monitor your bot** - check logs regularly: `flyctl logs`

---

**Ready?** Start with:
```bash
cd bot
python main.py
```

Then in another terminal:
```bash
python test_bot.py
```

Good luck! 🎉
