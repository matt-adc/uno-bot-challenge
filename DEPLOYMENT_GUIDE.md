# Deployment Guide - Fly.io

This guide explains how to deploy the UNO bot to Fly.io.

## Prerequisites

1. Fly.io credentials (from credentials.txt):
   - App name: `<your-app-name>`
   - Deploy token: `<your-deploy-token>`

2. Fly CLI installed (see below)

## Step 1: Install Fly CLI

**macOS/Linux**:
```bash
curl -L https://fly.io/install.sh | sh
```

**Windows (PowerShell)**:
```powershell
powershell -Command "iwr https://fly.io/install.ps1 -useb | iex"
```

## Step 2: Set Up Credentials

You have two options:

### Option A: Using Deploy Token (Recommended for CI/CD)

```bash
# Set the deploy token as environment variable
export FLY_API_TOKEN="your-deploy-token-here"
```

### Option B: Login Interactively

```bash
flyctl auth login
```

## Step 3: Update Configuration

Edit `fly.toml` and replace `your-app-name-here` with your actual Fly.io app name:

```toml
app = "your-actual-app-name"
```

## Step 4: Deploy

From the project root directory, run:

```bash
# Deploy the application
flyctl deploy

# Or with explicit token (if using Option A above)
FLY_API_TOKEN="your-token" flyctl deploy
```

## Step 5: Verify Deployment

```bash
# Check app status
flyctl status

# View logs
flyctl logs

# Test the health endpoint
curl https://your-app-name.fly.dev/

# Test the /play endpoint
curl -X POST https://your-app-name.fly.dev/play \
  -H "Content-Type: application/json" \
  -d '{
    "gameId": "test_game",
    "roundId": "test_round",
    "playerId": "bot_1",
    "hand": [
      {"id": "c1", "color": "red", "value": "5"},
      {"id": "c2", "color": "red", "value": "9"}
    ],
    "topCard": {"color": "red", "value": "7"},
    "opponents": []
  }'
```

## Troubleshooting

### Build Failures

If the build fails, check:
- Dockerfile syntax
- Dependencies in pyproject.toml
- Python version compatibility

View build logs:
```bash
flyctl logs --app your-app-name
```

### Runtime Errors

If the app deploys but doesn't work:

```bash
# View real-time logs
flyctl logs --app your-app-name

# SSH into the machine
flyctl ssh console --app your-app-name

# Check machine status
flyctl status --app your-app-name
```

### Health Check Failures

If health checks fail:
1. Ensure the app is listening on the correct port (8000)
2. Verify the `/` endpoint returns 200
3. Check health check configuration in fly.toml

### Memory Issues

If the app runs out of memory:
1. Increase memory in fly.toml:
   ```toml
   [[vm]]
     memory = "512mb"  # or "1gb"
   ```
2. Redeploy: `flyctl deploy`

## Updating the Bot

To deploy updates:

```bash
# Make your changes
# Test locally first
uv run pytest

# Deploy
flyctl deploy
```

## Monitoring

```bash
# View logs
flyctl logs

# Check metrics
flyctl metrics

# Open dashboard
flyctl dashboard
```

## Rolling Back

If a deployment fails:

```bash
# List releases
flyctl releases

# Rollback to previous version
flyctl releases rollback
```

## Environment Variables

If you need to add environment variables:

```bash
# Set a secret
flyctl secrets set MY_SECRET=value

# List secrets
flyctl secrets list
```

## Scaling

If you need more resources:

```bash
# Scale memory
flyctl scale memory 512

# Scale CPU
flyctl scale cpu 2

# Scale number of machines
flyctl scale count 2
```

## Useful Commands

```bash
# View app info
flyctl info

# View IP addresses
flyctl ips list

# View certificates
flyctl certs list

# Restart app
flyctl apps restart

# Destroy app (careful!)
flyctl apps destroy your-app-name
```

## Cost Considerations

Fly.io free tier includes:
- Up to 3 shared-cpu-1x VMs with 256MB RAM each
- 160GB bandwidth per month
- Shared IPv4 address

Our configuration uses:
- 1 VM with 256MB RAM
- Minimal bandwidth (game engine calls)
- Should stay within free tier

## Security Notes

1. **Never commit credentials**: Keep credentials.txt in .gitignore
2. **Use environment variables**: For sensitive data
3. **Rotate tokens**: If compromised
4. **Monitor logs**: For suspicious activity

## Support

- Fly.io Docs: https://fly.io/docs/
- Community Forum: https://community.fly.io/
- Status Page: https://status.flyio.net/
