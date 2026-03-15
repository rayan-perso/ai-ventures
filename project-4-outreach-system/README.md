# 🇦🇪 Dubai Business Outreach System

An AI-powered pipeline to find potential clients in Dubai, generate personalized social media samples, and draft WhatsApp outreach messages — ready for manual review before sending.

## 📦 What It Does

```
Scrape Google Maps → Qualify Leads → Generate Sample Posts → Draft WhatsApp Messages
```

1. **Scraper** — Finds businesses by category + area (restaurants, gyms, salons, clinics, etc.)
2. **Qualifier** — Filters to high-opportunity leads (no/weak social media, real phone number)
3. **Sample Generator** — Creates 3 tailored social media posts per business (via Ollama llama3.2)
4. **Outreach Drafter** — Crafts personalized WhatsApp messages with the sample posts embedded

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd project-4-outreach-system
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env — set GOOGLE_MAPS_API_KEY if you have one
# Leave empty to run in DEMO MODE (uses realistic mock data)
```

### 3. Run the Pipeline

```bash
# Basic run (demo mode — no API key needed)
python run_outreach.py --category "restaurants" --area "Dubai Marina" --limit 20

# With Google Maps API key set:
python run_outreach.py --category "gyms" --area "JBR" --limit 10
python run_outreach.py --category "salons" --area "Downtown Dubai" --limit 15
python run_outreach.py --category "clinics" --area "Business Bay" --limit 20
```

---

## 📂 Output Files

| File | Description |
|------|-------------|
| `leads/raw_leads.csv` | All scraped businesses with scores |
| `leads/qualified_leads.csv` | Filtered leads sorted by opportunity |
| `leads/samples/<business>/` | 3 sample posts per business |
| `leads/outreach_messages.csv` | Drafted WhatsApp messages (review before sending!) |

---

## 💰 How to Make Money With This

### The Business Model

You're selling social media content management to Dubai SMBs. Target: local restaurants, salons, gyms, clinics that have **poor or no social media presence**.

### Pricing Guide

| Package | Price | What's Included |
|---------|-------|-----------------|
| **Starter** | AED 500/month | 12 posts/month (3/week) — Instagram only |
| **Growth** | AED 1,000/month | 20 posts + stories + captions — Instagram + LinkedIn |
| **Premium** | AED 2,000/month | Full management: 30 posts, stories, replies, monthly strategy call |
| **One-Time Pack** | AED 300 | 10 posts, no recurring commitment |

### The Sales Flow

```
1. Run pipeline → Get 20 leads with drafted messages
2. WhatsApp each business (personalized message with 3 free samples)
3. Follow up after 3 days if no reply
4. Hop on a 15-min call to close
5. Charge first month upfront
```

### Expected Numbers (realistic)

- 50 messages sent → 3-5 replies (6-10%)
- 3-5 replies → 1-2 calls booked
- 1-2 calls → 0-1 client signed
- **1 client × AED 1,000 = AED 1,000/month recurring**
- Run 3 categories/week → 150 messages → 3-4 clients → AED 3,000-4,000/month

### Pro Tips

- **Best categories**: Restaurants (high volume, low social), beauty salons, fitness studios, medical clinics
- **Best areas**: Dubai Marina, JBR, Downtown, Business Bay, DIFC, JLT
- **Best day to send**: Tuesday–Thursday, 10am–2pm Dubai time
- **Follow-up**: Send once after 3 days, then stop (respect their time)

---

## 🔧 Configuration

### Google Maps API Key (Optional but Recommended)

Without API key: runs in demo mode with realistic mock data (good for testing).
With API key: scrapes real businesses from Google Maps.

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable **Places API**
3. Create an API key
4. Add to `.env`: `GOOGLE_MAPS_API_KEY=your_key_here`
5. Cost: ~$200 free credit/month → easily covers 1000+ searches

### Ollama Setup

Ollama must be running locally for post generation:

```bash
# Install Ollama (if not installed)
curl -fsSL https://ollama.ai/install.sh | sh

# Pull the model
ollama pull llama3.2

# Start Ollama (runs in background)
ollama serve
```

---

## 🏗️ Module Reference

### `scraper.py` — Google Maps Scraper
```bash
python scraper.py --category "restaurants" --area "Dubai Marina" --limit 20
```

### `qualifier.py` — Lead Qualifier
```bash
python qualifier.py
```

### `sample_generator.py` — Content Generator
```bash
python sample_generator.py --limit 5
```

### `outreach.py` — Message Drafter
```bash
python outreach.py --limit 10
```

### `run_outreach.py` — Full Pipeline
```bash
python run_outreach.py --category "restaurants" --area "Dubai Marina" --limit 20
python run_outreach.py --category "gyms" --area "JBR" --limit 10 --skip-samples
```

---

## ⚠️ Important Notes

- **Do NOT auto-send messages** — Always review drafts in `outreach_messages.csv` first
- **Personalize** — The AI drafts are a starting point; tweak to match your voice
- **Respect limits** — Don't send to the same business twice (track in your spreadsheet)
- **Compliance** — WhatsApp Business allows outreach to potential customers; use your Business account

---

## 📈 Scaling Up

Once you have 3-5 clients, consider:

1. **Hire a VA** (AED 1,500-2,000/month) to handle message sending and first replies
2. **Automate posting** — Use `project-1-social-automation` to auto-post approved content
3. **Build a portfolio** — Document client results and use as social proof for new leads
4. **Raise prices** — After 10 clients, move premium package to AED 3,000+

---

*Built with: Python, OpenAI-compatible API (Ollama), Google Places API*
