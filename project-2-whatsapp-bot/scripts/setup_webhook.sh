#!/bin/bash
# ──────────────────────────────────────────────────────────────────────────────
# Register your webhook URL with Meta's WhatsApp Cloud API.
# Run this once after deploying your server.
# Requires: WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_APP_ID in .env
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

# Load .env
if [ -f ../.env ]; then
  export $(grep -v '^#' ../.env | xargs)
fi

if [ -z "${WHATSAPP_ACCESS_TOKEN:-}" ]; then
  echo "ERROR: WHATSAPP_ACCESS_TOKEN not set"
  exit 1
fi

WEBHOOK_URL="${1:-}"
if [ -z "$WEBHOOK_URL" ]; then
  echo "Usage: ./setup_webhook.sh https://yourdomain.com/webhook"
  exit 1
fi

APP_ID="${WHATSAPP_APP_ID:-}"
if [ -z "$APP_ID" ]; then
  echo "ERROR: WHATSAPP_APP_ID not set in .env"
  echo "Find it at https://developers.facebook.com/apps/ → your app settings"
  exit 1
fi

echo "Registering webhook: $WEBHOOK_URL"

curl -s -X POST "https://graph.facebook.com/v19.0/${APP_ID}/subscriptions" \
  -H "Content-Type: application/json" \
  -d "{
    \"object\": \"whatsapp_business_account\",
    \"callback_url\": \"${WEBHOOK_URL}\",
    \"verify_token\": \"${WHATSAPP_WEBHOOK_VERIFY_TOKEN}\",
    \"fields\": [\"messages\"]
  }" \
  -G --data-urlencode "access_token=${WHATSAPP_ACCESS_TOKEN}" | python3 -m json.tool

echo ""
echo "Done. If you see {\"success\": true}, your webhook is registered."
echo "If you see an error, check your App ID and token."
