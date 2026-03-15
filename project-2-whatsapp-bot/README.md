# WhatsApp Business Bot

A production-ready AI-powered WhatsApp assistant for UAE small businesses. Handles customer FAQs, lead capture, appointment enquiries, and escalation — automatically, 24/7.

Built on Meta's WhatsApp Cloud API (free tier covers most SMB volumes) + OpenAI/Anthropic for the AI brain.

---

## What It Does

- **Answers FAQs** — services, prices, location, hours — from your bot config
- **Captures leads** — name, service interest, preferred time — naturally in conversation
- **Out-of-hours handling** — auto-replies when closed, no message goes unanswered
- **Escalation detection** — catches frustrated customers and routes them to a human immediately
- **Lead notifications** — pings the business owner on WhatsApp the moment a lead is captured
- **Conversation memory** — remembers context within a session (Redis-backed)
- **Bilingual** — responds in Arabic or English based on what the customer writes
- **Interactive buttons** — supports quick-reply buttons for common actions

---

## Tech Stack

- Python 3.10+ / FastAPI / uvicorn
- Meta WhatsApp Cloud API (official, free, no monthly fee)
- OpenAI GPT-4o-mini or Anthropic Claude Haiku
- Redis for conversation state (falls back to in-memory if Redis unavailable)
- pydantic-settings for config management

---

## Setup

### Step 1: Meta Developer Setup (one-time, ~30 min)

1. Go to [developers.facebook.com](https://developers.facebook.com) → Create App → Business
2. Add WhatsApp product
3. Get a test phone number (free) or connect a real business number
4. Note your **Phone Number ID** and generate a **Permanent Access Token**
5. You'll register the webhook URL in Step 3

### Step 2: Deploy the Bot

```bash
# 1. Install dependencies
cd project-2-whatsapp-bot
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Fill in: WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_ACCESS_TOKEN,
#          WHATSAPP_WEBHOOK_VERIFY_TOKEN (make up a secret string),
#          OPENAI_API_KEY, and business details

# 3. Set up bot personality for your client
cp data/bot_config.example.json data/bot_config.json
# Edit data/bot_config.json — services, FAQs, hours, etc.

# 4. Start the server
uvicorn app:app --host 0.0.0.0 --port 8000

# For production, use:
uvicorn app:app --host 0.0.0.0 --port 8000 --workers 2
```

The server needs to be publicly accessible for Meta's webhook. Options:
- **Quick test:** `ngrok http 8000` (free, gives you a public URL)
- **Production:** Deploy to a $5/month VPS (Hetzner, DigitalOcean, Contabo)

### Step 3: Register Webhook

```bash
# After your server is running and publicly accessible:
cd scripts
./setup_webhook.sh https://yourdomain.com/webhook
```

Or register manually in Meta Developer Portal → WhatsApp → Configuration → Webhook.

---

## Verify It Works

```bash
# Health check
curl http://localhost:8000/health

# Test message (Meta sends a test message to your registered number)
# Just send a WhatsApp message to your test number and watch the bot reply
```

---

## View Captured Leads

```bash
# Add LEADS_TOKEN=mysecrettoken to .env
curl "https://yourdomain.com/leads?token=mysecrettoken"
```

---

## How to Make Money With This

### Who to Sell To (Dubai/UAE Focus)
- **Salons & spas** — high appointment volume, WhatsApp-heavy clients
- **Restaurants & cafes** — reservations, menu questions, catering enquiries
- **Clinics & dental practices** — appointment booking, service queries
- **Real estate agents** — pre-qualifying buyer/renter leads automatically
- **Gyms & fitness studios** — membership enquiries, class schedules
- **Any SMB getting 20+ WhatsApp messages/day** — they're drowning in it

### Pricing Model

| Service | Price |
|---------|-------|
| **Setup + configuration** | AED 2,500–5,000 (~$680–1,360) one-time |
| **Monthly hosting + maintenance** | AED 500–1,500/month (~$135–410/month) |
| **Extra: Arabic/English config** | AED 500 add-on |
| **Extra: CRM integration** (Zoho, HubSpot) | AED 1,500–3,000 one-time |

### What Your Monthly Retainer Covers
- Server hosting (your VPS costs ~$5–10/month)
- Bot monitoring and uptime
- Monthly bot config updates (new menu items, promotions, hours)
- Lead report delivered monthly
- API costs (typically <$20/month for a busy SMB)

### Revenue Target

| Clients | Setup Revenue | Monthly Recurring |
|---------|--------------|------------------|
| 3 clients | AED 9,000–15,000 | AED 3,000–4,500/month |
| 5 clients | AED 12,500–25,000 | AED 5,000–7,500/month |
| 10 clients | AED 25,000–50,000 | AED 10,000–15,000/month |

**At 10 clients: AED 10,000–15,000/month recurring (~$2,700–4,100/month)**

### How to Pitch It

**The demo close:** Ask a business owner to message their own WhatsApp number. Show them the bot answering in real-time, capturing their lead, notifying them instantly. Most SMBs can't believe it exists.

**Cold outreach:** 
- Visit salons, clinics, restaurants in your area
- Show them: "Right now, someone messaged you and got no reply. Here's what would have happened instead."
- Leads left on the table are money they're losing every day

**Fiverr/Upwork:** List as "WhatsApp Business Chatbot Setup UAE" — strong demand, low competition at the quality level this tool delivers

---

## Customising for a New Client

1. Copy `data/bot_config.example.json` to `data/bot_config.json`
2. Fill in services, prices, FAQs, hours, location, booking link
3. Restart the server
4. Done — that's your client onboarding process

For multiple clients on one server: pass `bot_config_path` per-tenant (minor extension needed).

---

## Files

```
project-2-whatsapp-bot/
├── app.py                      # FastAPI app — webhooks, routes
├── config.py                   # Settings (pydantic-settings)
├── storage.py                  # Conversation state + lead storage
├── handlers/
│   ├── ai_handler.py           # AI response generation, lead extraction
│   └── whatsapp.py             # Meta WhatsApp Cloud API client
├── data/
│   └── bot_config.example.json # Client config template
├── scripts/
│   └── setup_webhook.sh        # Register webhook with Meta
├── requirements.txt
└── .env.example
```
