# AI Social Media Content Engine

Generates weeks of platform-ready social media content for any business — Instagram, LinkedIn, Facebook, Twitter/X, TikTok — in minutes. Built to be sold as a done-for-you service or productised as a subscription tool.

---

## What It Actually Does

- Takes a brand profile JSON (you fill in once per client) and generates a full multi-week content calendar
- Each post is written specifically for its platform: Instagram captions with hashtags, LinkedIn thought leadership, punchy Twitter/X, etc.
- Exports a **Buffer-compatible CSV** you can import in one click, plus a full CSV and JSON
- Optionally pushes directly to Buffer via API
- Tracks API cost per run (typically under $0.20 for a month of content)
- Cost guardrail: stops if a run would exceed a set USD limit

---

## Setup

```bash
# 1. Clone / navigate to project dir
cd project-1-social-automation

# 2. Create a virtual environment
python3 -m venv venv && source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment
cp .env.example .env
# Edit .env — add your OpenAI API key (or Anthropic)

# 5. Set up your first client brand profile
cp brands/example_client.json brands/my_client.json
# Edit brands/my_client.json with the client's info
```

---

## Usage

```bash
# Generate 2 weeks of content for a client
python generate.py --brand brands/my_client.json --weeks 2

# Generate 4 weeks, Instagram + LinkedIn only
python generate.py --brand brands/my_client.json --weeks 4 --platforms instagram linkedin

# Preview schedule + cost estimate (no API calls)
python generate.py --brand brands/my_client.json --weeks 2 --dry-run

# Generate AND push directly to Buffer
python generate.py --brand brands/my_client.json --weeks 2 --push-buffer

# Custom start date
python generate.py --brand brands/my_client.json --weeks 4 --start-date 2026-04-01
```

**Output** (in `./output/<client_name>_<date>/`):
- `content_calendar.csv` — full calendar with all columns, for your review
- `buffer_import.csv` — ready to import directly into Buffer
- `posts.json` — structured JSON for any custom workflow

---

## How to Make Money With This

### Who to sell to
- Dubai/UAE restaurants, cafes, gyms, clinics, salons, spas
- Real estate agents and small brokerages
- E-commerce brands and online stores
- Professional services (accountants, lawyers, consultants)
- Any business that posts on social media but has no strategy

### Service Packages

| Package | What's Included | Price/Month |
|---------|----------------|-------------|
| **Starter** | 12 posts/month (3/week), 1 platform, basic brand profile setup | **$400–600/mo** |
| **Growth** | 20 posts/month, 2 platforms, monthly review call | **$800–1,200/mo** |
| **Premium** | 30 posts/month, 3+ platforms, weekly review, image brief included | **$1,500–2,500/mo** |
| **Agency White-label** | Unlimited clients, your branding, monthly license | **$300–500/mo** |

### One-time Packages

| Package | What's Included | Price |
|---------|----------------|-------|
| **90-Day Starter Pack** | 3 months of content, 2 platforms | **$500–800** |
| **Brand Content Audit + Pack** | Review existing content + 30 AI posts | **$300–500** |
| **Launch Pack** | New business? 60 posts to hit the ground running | **$600–900** |

### Your Actual Time Per Client (With This Tool)
- First setup (brand profile + review): ~2 hours
- Monthly refresh + QA: ~45 min
- **Net profit at $600/month client after API costs (~$5):** ~$590/month per client

### Path to $5,000/Month
- 8 Starter clients at $600/month = $4,800/month
- Or 5 Growth clients at $1,000/month = $5,000/month
- Time investment: ~10 hours/month total

---

## How to Pitch It

### The Elevator Pitch
*"I use AI to write a full month of Instagram and LinkedIn content for your business in about a day — posts, hashtags, all formatted and ready to schedule. You approve it, we schedule it, and you never worry about 'what do I post today' again. Starting at $500/month."*

### Free Demo Close (Works Well)
1. Ask for their Instagram handle and a quick brief (5 min call or a voice note)
2. Generate 5 sample posts with their actual brand
3. Send them — no charge, no pitch deck
4. Most businesses are shocked by the quality and convert on the spot

### Where to Find Clients in Dubai
- Dubai Chamber of Commerce business listings
- Instagram: search by Dubai neighbourhood hashtags, DM businesses with low-quality content
- LinkedIn: search "marketing manager Dubai SMB"
- Personal network: restaurants, gyms, salons you already visit
- Fiverr / Upwork: start with one-off packages, convert to retainer

---

## Tech Stack

- Python 3.10+
- OpenAI GPT-4o-mini (default) or GPT-4o for premium output
- Anthropic Claude Haiku as alternative (cheaper, slightly less creative)
- pandas for CSV generation
- rich for CLI output
- tenacity for API retry logic
- pydantic for data validation
- httpx for Buffer API calls
