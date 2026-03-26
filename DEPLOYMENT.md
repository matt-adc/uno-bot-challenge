# Deploying to Fly.io

This guide walks through deploying the UNO bot to Fly.io step-by-step.

## Prerequisites

1. **Fly.io App Name and Deploy Token**
   - You should have received these from the challenge organizers
   - Example: app name = `team-alpha-uno`, deploy token = `FlyV1...`

2. **Fly.io CLI**
   - Install from: https://fly.io/docs/getting-started/installing-flyctl/
   - For Mac: `brew install flyctl`
   - For others: `curl -L https://fly.io/install.sh | sh`

3. **Docker** (optional for local testing)
   - Install from: https://www.docker.com/products/docker-desktop

## Step 1: Update fly.toml

Edit `bot/fly.toml` and replace `YOUR_APP_NAME` with your actual app name:

```toml
app = "team-alpha-uno"  # ← Replace with your app name
```

## Step 2: Authenticate with Fly.io

Set your deploy token as an environment variable:

```bash
export FLY_API_TOKEN="FlyV1..."  # ← Replace with your token
```

Or on Windows (PowerShell):
```powershell
$env:FLY_API_TOKEN="FlyV1..."
```

Verify authentication:
```bash
flyctl auth whoami
```

## Step 3: Deploy the Bot

From the `bot/` directory, run:

```bash
flyctl deploy
```

This will:
1. Build the Docker image
2. Upload it to Fly.io
3. Deploy and start the app
4. Show you the deployment URL

Output example:
```
...
 ✔ Image built successfully
 ✅ Image successfully pushed to registry
 ✔ App deployed successfully
 ✔ Deployment machine started and passed initial health checks

...

Visit your newly deployed app at https://team-alpha-uno.fly.dev
```

## Step 4: Verify Deployment

Test your bot is running:

```bash
curl https://team-alpha-uno.fly.dev/health
```

Expected response:
```json
{"status": "healthy"}
```

You can also test the /play endpoint:

```bash
curl -X POST https://team-alpha-uno.fly.dev/play \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test",
    "round_number": 1,
    "player_id": "bot-test",
    "hand": [
      {"id": "c1", "color": "red", "value": "5"}
    ],
    "discard_top": {"id": "c0", "color": "red", "value": "3"},
    "opponents": []
  }'
```

## Step 5: Monitor Your Bot

Check logs in real-time:

```bash
flyctl logs
```

Check app status:

```bash
flyctl status
```

View resource usage:

```bash
flyctl stats
```

## Step 6: Redeploy After Code Changes

After you make changes to your bot code:

```bash
cd bot
flyctl deploy
```

That's it! The changes will be built and deployed automatically.

## Troubleshooting

### "Could not authenticate" error

Make sure your deploy token is set:
```bash
echo $FLY_API_TOKEN
```

If empty, re-run:
```bash
export FLY_API_TOKEN="your-token-here"
```

### Deployment fails with Docker error

Make sure Docker is running. On Mac:
```bash
open -a Docker
```

### App is deployed but /health returns error

Check the logs to see what's failing:
```bash
flyctl logs
```

Look for Python errors or startup issues.

### App loads but /play returns errors

1. Check logs: `flyctl logs`
2. Test locally first: `python bot/main.py`
3. Run local tests: `python bot/test_bot.py`

### High response times

Your machine might be too small. Increase resources in `fly.toml`:

```toml
[[vm]]
  memory = "512mb"  # Increase from 256mb
  cpus = 2         # Increase from 1
```

Then redeploy: `flyctl deploy`

## Cost Optimization

The default `fly.toml` uses minimal resources (256MB, 1 CPU shared). This is usually fine for a simple bot.

If you need to optimize costs:
- `auto_stop_machines = true` - stops VMs when idle
- Run multiple smaller instances instead of one large one
- Monitor usage: `flyctl scale show`

## After the Challenge

To delete your app (stop incurring costs):

```bash
flyctl destroy
```

⚠️ This is irreversible.

## Support

For Fly.io-specific issues:
- Docs: https://fly.io/docs/
- Community: https://community.fly.io/

For UNO challenge issues:
- Contact the challenge organizers
