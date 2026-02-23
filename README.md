# RefurbAlerts — Apple Refurb Restock Alert Service

Apple-aesthetic landing page + email alert infrastructure for the RefurbAlerts subscription business.

## Architecture

```
Apple Refurb Store (checked every 5 min)
  └── apple-refurb-watch/watcher.py
        ├── Telegram alert → Aimee (owner)
        └── Email alerts → subscribers (via Resend)

Stripe (payment processing)
  └── Webhook → stripe_webhook.py (port 4242)
        ├── checkout.session.completed → add subscriber + welcome email
        └── customer.subscription.deleted → deactivate subscriber

Landing page → GitHub Pages (https://clawdberry-pi.github.io/refurb-alerts-site/)
```

## Setup Checklist

### ✅ Done
- [x] Landing page deployed to GitHub Pages
- [x] `refurb_subscribers` table in Supabase (tronhttwvrfhnjopwkwi)
- [x] Watcher updated to fan out email alerts to subscribers

### 🔲 Needs Aimee
1. **Resend account** → API key → `op://openclaw_write/Resend API Key/password`
2. **Stripe** → Payment Link ($5/mo) → webhook secret → `op://openclaw_write/Stripe Webhook Secret/password`
3. **Public webhook URL** → Cloudflare Tunnel or Railway (see below)
4. **Custom domain** (optional) → CNAME to `clawdberry-pi.github.io` + update `FROM_EMAIL` in `email_alerts.py`

## Running the Webhook Server

```bash
# Install as systemd service
sudo cp refurb-webhook.service /etc/systemd/system/
sudo systemctl enable refurb-webhook
sudo systemctl start refurb-webhook

# Or run directly
python3 stripe_webhook.py
```

## Public Webhook URL Options

### Option A: Cloudflare Tunnel (recommended, free)
```bash
# Install cloudflared
curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64.deb -o cloudflared.deb
sudo dpkg -i cloudflared.deb

# Expose port 4242 publicly
cloudflared tunnel --url http://localhost:4242
```
Copy the `*.trycloudflare.com` URL → use as Stripe webhook endpoint.

For a stable URL, create a free Cloudflare account and set up a named tunnel with a custom domain.

### Option B: Railway (free hobby tier)
Deploy `stripe_webhook.py` to Railway — gets a stable `*.up.railway.app` URL.

## Files

| File | Purpose |
|------|---------|
| `index.html` | Landing page (GitHub Pages) |
| `subscribers.py` | Supabase subscriber CRUD |
| `email_alerts.py` | Resend email sender |
| `stripe_webhook.py` | Stripe event handler (HTTP server, port 4242) |
| `migration_subscribers.sql` | DB schema (already applied) |
| `run_webhook.sh` | Startup script for systemd |
| `refurb-webhook.service` | systemd unit file |
