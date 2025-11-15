# n8n Integration Setup Guide

This guide explains how to set up n8n and configure the integration with the AI Workflow Builder.

## Prerequisites

- Running n8n instance (cloud or self-hosted)
- Access to n8n settings
- Admin privileges in n8n

## Option 1: Use n8n Cloud (Easiest)

### Step 1: Sign Up for n8n Cloud

1. Go to https://n8n.io/cloud
2. Create an account
3. Choose a plan (free tier available)
4. Access your n8n instance at `https://YOUR_WORKSPACE.app.n8n.cloud`

### Step 2: Get API Key

1. Log in to your n8n Cloud instance
2. Click on **Settings** (gear icon)
3. Navigate to **API**
4. Click **Create API Key**
5. Give it a name (e.g., "Workflow Builder")
6. Copy the API key (you won't see it again!)

### Step 3: Configure Application

Add to your `.env` file:

```bash
N8N_BASE_URL=https://YOUR_WORKSPACE.app.n8n.cloud
N8N_API_KEY=your_copied_api_key_here
```

## Option 2: Self-Host n8n (Advanced)

### Step 1: Install n8n

#### Using Docker (Recommended)

```bash
docker run -d \
  --name n8n \
  -p 5678:5678 \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e N8N_BASIC_AUTH_USER=admin \
  -e N8N_BASIC_AUTH_PASSWORD=your_password \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```

#### Using npm

```bash
npm install n8n -g
n8n start
```

### Step 2: Enable API Access

Edit your n8n configuration file or set environment variables:

```bash
# Enable API
N8N_API_ENABLED=true

# Optional: Secure with API key
N8N_API_KEY=your_custom_api_key
```

Restart n8n:

```bash
docker restart n8n
# or
systemctl restart n8n  # if using systemd
```

### Step 3: Get API Key

#### If you set N8N_API_KEY:
Use that value.

#### If using n8n's built-in API key management:
1. Access n8n UI at `http://localhost:5678`
2. Go to **Settings** > **API**
3. Create a new API key
4. Copy the key

### Step 4: Configure Application

Add to your `.env` file:

```bash
N8N_BASE_URL=http://localhost:5678
N8N_API_KEY=your_api_key_here
```

If your n8n is on a different server:
```bash
N8N_BASE_URL=http://your-n8n-server:5678
```

## Configuring Credentials in n8n

The AI Workflow Builder generates workflows that reference credentials by name. You must manually create these credentials in n8n.

### Common Credentials to Set Up

#### Gmail

1. In n8n, go to **Credentials** > **New**
2. Select **Gmail OAuth2 API**
3. Follow the setup wizard:
   - Create Google Cloud project
   - Enable Gmail API
   - Create OAuth2 credentials
   - Add redirect URI: `https://YOUR_N8N_URL/rest/oauth2-credential/callback`
   - Copy Client ID and Client Secret to n8n
   - Authorize access
4. **Save** with name: `gmail_account`

#### Slack

1. Go to **Credentials** > **New**
2. Select **Slack OAuth2 API**
3. Follow setup:
   - Create Slack app at https://api.slack.com/apps
   - Add OAuth scopes (chat:write, channels:read, etc.)
   - Install app to workspace
   - Copy OAuth token
   - Paste in n8n
4. **Save** with name: `slack_api`

#### HTTP Basic Auth

1. Go to **Credentials** > **New**
2. Select **HTTP Basic Auth**
3. Enter username and password
4. **Save** with name: `api_auth`

#### Other Services

Follow the same pattern:
1. Create credential in n8n
2. Use a descriptive, consistent name
3. The AI will reference these credentials by name

### Naming Convention

Use clear, consistent names:
- `gmail_account`
- `slack_workspace`
- `google_sheets_api`
- `api_auth`
- `database_credentials`

The AI will use these names in generated workflows.

## Testing the Integration

### Step 1: Test API Connection

From your server:

```bash
# Test health
curl http://localhost:8000/api/v1/health/n8n
```

Expected response:
```json
{
  "status": "ok",
  "n8n": "connected"
}
```

### Step 2: Generate a Test Workflow

1. Open the frontend: `http://localhost:3000`
2. Enter a simple prompt:
   ```
   Create a workflow that triggers every hour
   ```
3. Click **Generate Workflow**
4. Wait for completion
5. Check n8n UI for the new workflow

### Step 3: Verify in n8n

1. Log in to n8n
2. Go to **Workflows**
3. You should see the generated workflow (inactive)
4. Open it to review
5. Click **Activate** if it looks correct

## Workflow Lifecycle

### 1. Generation
- AI generates workflow JSON
- Validates structure
- Creates workflow in n8n (inactive)

### 2. Staging
- Workflow is created but not active
- Visible in n8n UI
- User can review and modify

### 3. Activation
- User clicks "Activate" in the app
- Or manually activates in n8n UI
- Workflow starts running

### 4. Management
- Edit in n8n UI as needed
- Deactivate when not needed
- Delete if no longer required

## Advanced Configuration

### Using Multiple n8n Instances

If you have multiple n8n instances (dev, staging, prod):

#### Development
```bash
N8N_BASE_URL=http://localhost:5678
N8N_API_KEY=dev_api_key
```

#### Production
```bash
N8N_BASE_URL=https://n8n.yourcompany.com
N8N_API_KEY=prod_api_key
```

### n8n Behind Reverse Proxy

If n8n is behind nginx/caddy:

```bash
N8N_BASE_URL=https://n8n.yourdomain.com
N8N_API_KEY=your_api_key
```

Ensure the reverse proxy forwards API requests:
```nginx
location /api/v1/ {
    proxy_pass http://localhost:5678/api/v1/;
}
```

### n8n with Authentication

If n8n uses basic auth:

```bash
N8N_BASE_URL=https://user:password@n8n.yourdomain.com
# or
N8N_BASE_URL=https://n8n.yourdomain.com
# and handle auth in the n8n_client.py if needed
```

## Troubleshooting

### "n8n connection failed"

Check:
1. n8n is running: `curl http://localhost:5678/healthz`
2. API is enabled in n8n settings
3. API key is correct
4. URL is correct (include protocol: http/https)
5. No firewall blocking connection

### "Invalid API key"

1. Regenerate API key in n8n
2. Update `.env` file
3. Restart backend: `docker compose restart backend`

### "Workflow creation failed"

Check n8n logs:
```bash
docker logs n8n
```

Common issues:
- Invalid workflow JSON
- Missing required fields
- n8n version incompatibility

### "Credentials not found"

When a generated workflow fails with missing credentials:

1. Check workflow in n8n UI
2. Identify which credential is missing
3. Create it in n8n with the expected name
4. Re-save the workflow

## Security Best Practices

### 1. API Key Security

- **Never commit** API keys to git
- Use environment variables only
- Rotate keys regularly
- Use separate keys for dev/prod

### 2. n8n Access Control

- Enable authentication on n8n
- Use HTTPS for production
- Restrict API access by IP if possible
- Use strong passwords

### 3. Credential Management

- Store credentials in n8n, not in this app
- Use OAuth where possible (Gmail, Slack, etc.)
- Enable 2FA on service accounts
- Audit credential usage regularly

## n8n Workflow Best Practices

### Organizing Workflows

Use tags in n8n:
- `ai-generated` for all AI-created workflows
- `production` vs `testing`
- By service: `gmail`, `slack`, etc.

### Monitoring Workflows

1. Enable error workflow in n8n
2. Set up notifications for failures
3. Review execution history regularly
4. Test workflows after generation

### Optimizing Workflows

Generated workflows are functional but may not be optimal:

1. **Review before activating**: Check logic and parameters
2. **Adjust schedules**: Fine-tune timing for your needs
3. **Add error handling**: Add IF nodes for edge cases
4. **Optimize data flow**: Minimize API calls
5. **Add descriptions**: Document what the workflow does

## Extending the Integration

### Custom Workflow Templates

You can add custom n8n workflow templates to the knowledge base:

1. Create example workflows in n8n
2. Export as JSON
3. Add to `backend/app/kb_ingest/ingest_n8n_docs.py`
4. Re-run ingestion script

### Workflow Validation

To add custom validation rules:

1. Edit `backend/app/validation/workflow_validator.py`
2. Add checks for your specific requirements
3. Rebuild and restart backend

## Resources

- [n8n Documentation](https://docs.n8n.io/)
- [n8n API Documentation](https://docs.n8n.io/api/)
- [n8n Credentials Guide](https://docs.n8n.io/credentials/)
- [n8n Community](https://community.n8n.io/)

## Next Steps

1. Create essential credentials in n8n
2. Test workflow generation
3. Review and activate generated workflows
4. Set up monitoring and alerts
5. Start automating!
