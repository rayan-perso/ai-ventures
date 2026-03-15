# Dubai Real Estate Listing Generator

Generates professional, platform-ready property listing copy for Dubai's top portals — in English, Arabic, or both — in seconds. Built specifically for the Dubai/UAE market with authentic neighbourhood knowledge baked in.

Supports: **Property Finder · Bayut · Dubizzle · Instagram · WhatsApp brief · Email**

---

## The Problem It Solves

Dubai real estate agents list 10–50+ properties per month. Writing unique, compelling copy for each property — across multiple platforms, in two languages — is hours of work. This tool does it in under a minute per property.

---

## What It Generates

For each property, across each platform:
- **Platform-specific copy** — Property Finder listings read differently from Instagram captions and WhatsApp briefs. Each is tuned for its audience.
- **Dubai neighbourhood context** — knows Downtown, Marina, Palm Jumeirah, JVC, DIFC, Creek Harbour and more. Adds authentic local lifestyle detail automatically.
- **Arabic output** — proper Gulf Arabic, not machine-translated English. Uses gpt-4o for best quality.
- **Investment angle** — automatically weaves in yields, capital appreciation, Golden Visa eligibility where relevant.

---

## Setup

```bash
cd project-3-realestate-listings
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add your OPENAI_API_KEY (use gpt-4o for Arabic, gpt-4o-mini is fine for English)
```

---

## Usage

### Interactive mode (quickest for one-off listings)
```bash
python generate.py
# Prompts you for all property details
```

### From a JSON file
```bash
# Copy and edit the template
cp templates/property.example.json my_property.json

python generate.py --input my_property.json
```

### Specific platforms only
```bash
python generate.py --input my_property.json --platforms property_finder bayut instagram_caption
```

### Bilingual (English + Arabic)
```bash
python generate.py --input my_property.json --language both
```

### Batch: process a whole folder of properties
```bash
# Put multiple property JSON files in a folder
python generate.py --batch ./properties/

# Batch + bilingual
python generate.py --batch ./properties/ --language both
```

---

## Output

All output saved to `./output/<property_slug>/`:

| File | Contents |
|------|----------|
| `listings.txt` | Clean text file, one listing per platform — copy-paste ready |
| `listings.xlsx` | Excel workbook, one tab per platform — send to client for review |
| `listings.json` | Structured JSON for any integration or automation |

---

## Available Platforms

| Key | Platform | Best for |
|-----|----------|---------|
| `property_finder` | Property Finder | Main UAE sales/rentals portal |
| `bayut` | Bayut | Second biggest UAE portal |
| `dubizzle` | Dubizzle | Classifieds, budget-market |
| `instagram_caption` | Instagram | Social media marketing |
| `whatsapp_brief` | WhatsApp | Agent-to-client messages |
| `email` | Email | Drip campaigns, prospect follow-up |

---

## How to Make Money With This

### Who to sell to

**Primary market:**
- Individual real estate agents (Dubai has 50,000+ licensed agents)
- Small boutique brokerages (5–20 agents)
- Real estate marketing agencies

**Pitch:** *"I write your Property Finder and Instagram listings for you — in English and Arabic — in less time than it takes you to photograph the unit."*

### Service Pricing

| Package | What's Included | Price |
|---------|----------------|-------|
| **Per listing** | 1 property × all 5 platforms (EN) | **AED 99–149** (~$27–40) |
| **Per listing (bilingual)** | 1 property × all 5 platforms (EN + AR) | **AED 199–299** (~$54–81) |
| **Monthly retainer — small agent** | Up to 10 listings/month (EN) | **AED 750–1,200/month** (~$200–330) |
| **Monthly retainer — active agent** | Up to 30 listings/month (EN + AR) | **AED 2,000–3,500/month** (~$545–950) |
| **Agency license** | Unlimited listings, white-labeled | **AED 3,000–5,000/month** (~$820–1,360) |

### Revenue Examples

- **10 retainer clients at AED 1,500/month = AED 15,000/month (~$4,080/month)**
- Your API cost for 300 listings/month ≈ $15–30
- Net margin: ~99%

### How to Find Clients

1. **LinkedIn + cold DM:** Search "real estate agent Dubai" — hundreds of active agents posting listings with generic copy. Show them a before/after.
2. **Instagram:** Look at real estate agent accounts. Reply to stories with a free demo listing.
3. **Real estate expos:** Cityscape Dubai and similar events — agents there are your exact customer.
4. **Agency cold outreach:** Email small brokerages. Subject line: *"30 property listings written in Arabic and English — automatically"*
5. **Freelance platforms:** Fiverr / Upwork — list as "Dubai property listing copywriter" and use the AI as your engine. No one needs to know.

### The Fiverr Angle
List on Fiverr as a human copywriter specialising in Dubai real estate. Charge AED 150–300 per listing manually, deliver in 24 hours. You generate it in 30 seconds. At 20 orders/month = AED 3,000–6,000 with almost no time investment.

---

## Dubai Neighbourhoods Supported

Downtown Dubai · Dubai Marina · Palm Jumeirah · Business Bay · JVC · Arabian Ranches · DIFC · Emaar Beachfront · Dubai Creek Harbour · Generic Dubai fallback

Adding a new neighbourhood: edit `dubai_knowledge.py` and add to the `DUBAI_NEIGHBOURHOODS` dict.

---

## Files

```
project-3-realestate-listings/
├── generate.py            # CLI entry point (interactive + file + batch)
├── listing_engine.py      # Core generation logic + prompts
├── dubai_knowledge.py     # Neighbourhood data + platform configs
├── export.py              # Text, Excel, JSON exporters
├── config.py              # Settings
├── templates/
│   └── property.example.json
├── requirements.txt
└── .env.example
```
