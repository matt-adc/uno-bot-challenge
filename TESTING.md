# Testing the UNO Bot with uno-bot-server

This guide explains how to test your custom UNO bot against the test bots included in uno-bot-server.

## ⚡ Quick Start

```bash
cd uno-bot-server
bash start.sh
```

That's it! Your bot will run in the 50-round tournament and show results.

## ✅ What Happens

1. **Starts 4 bots** on different ports:
   - `simple` (8001) - basic test bot
   - `high` (8002) - prefers high-value cards  
   - `colour_1` (8003) - tracks color distribution
   - `custom` (8004) - **YOUR BOT** ← using simple_compatible_bot.py (no FastAPI overhead)

2. **Runs 50 rounds** of UNO with all bots at one table
3. **Displays final standings** with scores and wins

## 📊 Expected Results

Your bot should score **300-600 points** (lower is better):

```
=============== Game Results ===============
Bot Name         Points    Wins
simple           450       5
custom           500       4
high             550       3
colour_1         600       2
```

**Not** 6000+ points (which means it couldn't connect)

## 🎨 Two Approaches Available

### Approach 1: Simple Compatible Bot (Default) ✅ RECOMMENDED

Uses `simple_compatible_bot.py` - works directly with uno-bot-server protocol:
- **Pros**: Starts instantly, no dependency installation, reliable
- **Cons**: Standalone bot (not running your actual FastAPI code)
- **Status**: Currently the default in `start.sh`

```bash
bash start.sh
```

### Approach 2: FastAPI Adapter (Advanced)

Uses `custom_bot_adapter.py` - runs your actual FastAPI bot:
- **Pros**: Tests your actual FastAPI code locally
- **Cons**: Slower startup, dependency installation, FastAPI overhead
- **Status**: Available if you want to use it

To switch to FastAPI adapter:

1. Edit `uno-bot-server/start.sh` and change line ~19:
```bash
# FROM:
python -u simple_compatible_bot.py 8004 > "$LOGS_DIR/bot-8004.log" 2>&1 &

# TO:
python -u custom_bot_adapter.py 8004 > "$LOGS_DIR/bot-8004.log" 2>&1 &
```

2. Also change the sleep time:
```bash
# FROM:
sleep 1.0

# TO:
sleep 5.0
```

3. Run:
```bash
bash start.sh
```

## 🔧 Customizing Tests

### Change Number of Rounds

Edit `start.sh` and find:
```bash
--rounds 50
```

Change to:
```bash
--rounds 10      # Quick test
--rounds 100     # Long test
--rounds 5       # Ultra-quick test
```

Then run `bash start.sh`

### Change Opponent Bots

Edit `start.sh` and replace test bots:

```bash
# Current setup:
python -u bot/main.py         8001    # simple
python -u high_bot/main.py    8002    # high
python -u colour_bot/main.py  8003    # colour_1  
python -u simple_compatible_bot.py 8004    # your bot

# You can use any of these bots on any port:
# - bot/main.py (plays first valid card)
# - high_bot/main.py (prefers high-value cards)
# - colour_bot/main.py (tracks color distribution)
```

## 📈 Monitoring Tests

While `start.sh` is running, watch activity in another terminal:

### Watch your bot's logs:
```bash
tail -f logs/bot-8004.log
```

### Watch the game engine:
```bash
tail -f logs/engine.log
```

### Watch all logs:
```bash
tail -f logs/*.log
```

## 🎯 After the Test

### Results Show High Score (6000+)?

Same connection issue as before. Try:
1. Use simple bot (already the default) - should work ✓
2. If still failing, check: `cat logs/bot-8004.log`
3. Share error logs in debug

### Results Show Normal Score (300-600)?

✅ **Success!** Your bot is working!

Next steps:
1. Try different round counts (adjust `--rounds`)
2. Try different opponent combinations (edit bot lines)
3. Improve your strategy (`../bot/game_logic.py`)
4. Deploy to Fly.io (see [DEPLOYMENT.md](../DEPLOYMENT.md))

## 📁 File Structure

```
uno-bot-server/
├── start.sh                    ← Run this to test
├── logs/                       ← Logs created during test
│   ├── bot-8004.log
│   ├── engine.log
│   └── ...
├── simple_compatible_bot.py    ← Your bot (simple version)
├── custom_bot_adapter.py       ← Your bot (FastAPI version)
├── bot/                        ← Simple test bot
├── high_bot/                   ← High-value bot
├── colour_bot/                 ← Color tracking bot
├── engine/                     ← Game engine
└── ...

../bot/                         ← YOUR actual bot
├── main.py                     ← FastAPI server
├── game_logic.py              ← Strategy logic
├── requirements.txt            ← Dependencies
└── ...
```

## 🚀 Quick Commands

```bash
# Run 50-round tournament
bash start.sh

# Run 10-round quick test (edit first)
# (vim start.sh, change --rounds 50 to --rounds 10)
bash start.sh

# View results while running
tail -f logs/engine.log

# View your bot's logs
tail -f logs/bot-8004.log

# Clean up and run again
rm -rf logs/
bash start.sh

# Use FastAPI adapter instead (edit start.sh first)
bash start.sh

# Kill leftover processes
pkill -f "simple_compatible_bot\|custom_bot_adapter\|uvicorn"
```

## 💡 Understanding Scores

Lower score = better bot

- **0-300**: Excellent
- **300-500**: Very good (expect this range)
- **500-750**: Good
- **750-1000**: OK
- **1000+**: Struggling  
- **6000+**: Connection failed (not playing properly)

## 🐛 Troubleshooting

### Bot score is 6000+

Connection issue (bot not responding):
- Check logs: `cat logs/bot-8004.log`
- First verify simple bot is in use (check `start.sh` line ~19)
- If using FastAPI adapter, try simple bot instead
- See [DEBUG_BOT_ISSUES.md](../DEBUG_BOT_ISSUES.md)

### Some bots aren't starting

Check individual logs:
- `cat logs/bot-8001.log` (simple)
- `cat logs/bot-8002.log` (high)
- `cat logs/bot-8003.log` (colour)
- `cat logs/bot-8004.log` (your bot)

### Tournament doesn't complete

Check engine log: `cat logs/engine.log`

Common causes:
- Bot crashed/hung (check individual logs)
- Port conflicts (another test still running)
- Engine crashed (rare)

### Performance Issues

If tests are slow:
- Close other apps
- Reduce round count: `--rounds 10`
- Check CPU usage: `top` or `Activity Monitor`

## ✨ Summary

| Task | Command |
|------|---------|
| Run tournament | `bash start.sh` |
| View live logs | `tail -f logs/*.log` |
| Quick test (10 rounds) | Edit start.sh, change `--rounds 50` to `--rounds 10`, then `bash start.sh` |
| Use FastAPI adapter | Edit start.sh, replace `simple_compatible_bot.py` with `custom_bot_adapter.py`, increase sleep to 5.0 |
| Clean up logs | `rm -rf logs/` |
| Kill leftover processes | `pkill -f simple_compatible_bot` |

---

**Ready?** Just run:
```bash
cd uno-bot-server
bash start.sh
```

Good luck! 🚀
