# Fixing the Custom Bot Test Results

Your bot scored 7768 points because **the FastAPI server never started**. The adapter couldn't connect to it, so every move returned a default "draw" response, incurring massive penalties.

I've fixed the adapter startup code. Here's how to proceed:

## ✅ Quick Fix (Option 1: Use Improved Adapter)

The improved adapter now:
- ✓ Installs bot dependencies (pip install -r requirements.txt)
- ✓ Waits longer for FastAPI to start (up to 5 seconds)
- ✓ Provides better debugging if startup fails
- ✓ Logs every move for debugging

### Test the adapter first:

```bash
cd uno-bot-server
bash test_adapter.sh
```

This will:
1. Start just the adapter
2. Test `/health` endpoint
3. Test `/play` endpoint with a sample request
4. Show you logs if anything fails

If this passes, run the full tournament:
```bash
bash start.sh
```

---

## 🔄 Alternative (Option 2: Simple Compatible Bot)

If the adapter approach still has issues, I've created a simpler bot that works directly with uno-bot-server.

**Edit uno-bot-server/start.sh** and change this line:

```bash
# FROM:
python -u custom_bot_adapter.py 8004 > "$LOGS_DIR/bot-8004.log" 2>&1 &

# TO:
python -u simple_compatible_bot.py 8004 > "$LOGS_DIR/bot-8004.log" 2>&1 &
```

Then run:
```bash
bash start.sh
```

This bot uses the same simple strategy as your FastAPI bot but directly implements al the uno-bot-server protocol, avoiding the adapter overhead entirely.

---

## 🔧 What Changed

### Custom Adapter Improvements

1. **Dependencies installed**: Now runs `pip install -r requirements.txt` before starting FastAPI
2. **Longer startup wait**: Increased from 1s to 5s total wait time with retries
3. **Better logging**: Shows detailed status messages and errors
4. **Retry logic**: Tries 5 times to connect to health endpoint before giving up

### Files Updated

| File | Changes |
|------|---------|
| `custom_bot_adapter.py` | Better startup, error logging, dependency handling |
| `start.sh` | Increased sleep from 2s to 5s |
| `test_adapter.sh` | NEW: Test script to verify adapter works |
| `simple_compatible_bot.py` | NEW: Direct protocol implementation (fallback) |

---

## 📊 Understanding the Scores

When your bot couldn't connect:
- Engine got "draw" response for every move (10 point penalty each)
- Over 50 rounds × ~20 turns per round = ~1000 moves × 10 points = 10,000+ points
- Your actual score was 7768, so about 77% of moves were failing

Once the bot connects:
- You should see scores in the 300-600 range like the other bots
- This depends on your strategy and luck

---

## 🚀 Next Steps

### 1. Test Adapter Startup

```bash
cd uno-bot-server
bash test_adapter.sh
```

Watch for output like:
```
[adapter] Bot directory: /path/to/bot
[adapter] Installing bot dependencies...
[adapter] Bot dependencies installed
[adapter] Starting FastAPI bot on port 8104...
[adapter] Waiting for bot to start...
[adapter] ✓ Bot server started successfully on port 8104
Testing /health endpoint...
✓ Health check passed!
Testing /play endpoint...
✓ /play endpoint works!
```

### 2. Run Full Tournament

If test passes:
```bash
bash start.sh
```

Watch the logs:
```bash
# In another terminal:
tail -f logs/bot-8004.log
```

Should see entries like:
```
[adapter:8004] game-123/round-1/bot-custom: hand_size=7, action=play_card, card_id=card-xyz
```

### 3. Check Results

After tournament completes:
```
=============== Game Results ===============
Bot Name         Points    Wins    Avg/Round
custom          350       5       7.0
colour_1        369       6       7.4
high            524       2       10.5
simple          765       1       15.3
```

Expect scores in the **300-600 range** once the connection issue is fixed.

---

## 🐛 If Tests Still Fail

### Check logs:

```bash
cat logs/bot-8004.log
```

Look for:
- `ERROR: Cannot connect to bot` → Bot didn't start
- `ERROR: Bot process exited` → Python error in bot
- `No module named...` → Missing dependency

### If bot didn't start:

Check that your bot dependencies are correct:
```bash
cd ../bot
pip install -r requirements.txt  # Test install manually
python main.py                   # Test start manually
```

If manual start fails, there's an issue with your bot code itself.

### If dependencies fail:

Your `bot/requirements.txt` might have issues. Verify:
```bash
cd ../bot
python -m pip install -r requirements.txt
```

### Ask for help:

If you see specific errors, share:
```bash
cat logs/bot-8004.log          # Adapter logs
tail logs/engine.log            # Engine logs
```

---

## 💡 The Two Options Compared

| Feature | Adapter | Simple Bot |
|---------|---------|------------|
| Code reuse | Uses your FastAPI bot | Standalone copy |
| Complexity | More complex (translator) | Simple (direct protocol) |
| Startup time | Slower (installs deps) | Faster |
| Debugging | More layers | Simpler |
| Strategy | Your bot's logic | Simplified logic |

**Recommended**: Start with **adapter** (Option 1) since it uses your bot code. If issues persist, switch to **simple bot** (Option 2).

---

## ✅ Verification Checklist

- [ ] `bash test_adapter.sh` passes (or simple_compatible_bot works)
- [ ] Health check responds
- [ ] /play endpoint returns valid moves
- [ ] Bot scores in 300-600 range (not 7000+)
- [ ] Tournament completes without errors

Once all green, your bot is ready! 🎉

---

## Quick Commands Reference

```bash
# Test the adapter
cd uno-bot-challenge/uno-bot-server
bash test_adapter.sh

# Run full tournament
bash start.sh

# View logs
tail -f logs/bot-8004.log        # Bot logs
tail -f logs/engine.log           # Engine logs

# Switch to simple bot (edit start.sh first)
# Then: bash start.sh

# Kill leftover processes
pkill -f "custom_bot_adapter\|simple_compatible_bot\|uvicorn"
```

Good luck! Let me know the test results. 🚀
