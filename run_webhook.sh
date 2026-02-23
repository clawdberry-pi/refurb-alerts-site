#!/bin/bash
# Start the Stripe webhook server
# Meant to be run via systemd (see refurb-webhook.service)

set -e
cd "$(dirname "$0")"

# Ensure 1Password is available
export PATH="$HOME/.nvm/versions/node/v22.22.0/bin:$HOME/.local/bin:$PATH"

# Activate venv if it exists
VENV="$HOME/.openclaw/workspace/venv"
if [ -f "$VENV/bin/activate" ]; then
  source "$VENV/bin/activate"
fi

exec python3 stripe_webhook.py
