"""
Module 1 — Google Maps Business Scraper
Searches Google Maps for businesses in Dubai by category + area.
Extracts: name, phone, website, address, rating, review count, social presence.
Scores leads by opportunity (low social presence = high priority).
Saves to leads/raw_leads.csv
"""
import csv
import logging
import os
import re
import sys
import time
from pathlib import Path
from typing import Optional
import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

LEADS_DIR = Path(__file__).parent / "leads"
RAW_LEADS_CSV = LEADS_DIR / "raw_leads.csv"

FIELDNAMES = [
    "name",
    "phone",
    "website",
    "address",
    "rating",
    "review_count",
    "category",
    "area",
    "has_instagram",
    "has_facebook",
    "has_website",
    "social_score",
    "priority_score",
    "place_id",
    "source",
]

# Social media detection patterns
SOCIAL_PATTERNS = {
    "instagram": [r"instagram\.com", r"instagr\.am", r"@\w+\s*on instagram"],
    "facebook": [r"facebook\.com", r"fb\.com", r"fb\.me"],
}

CHAIN_KEYWORDS = [
    "mcdonald", "kfc", "burger king", "subway", "pizza hut", "domino",
    "starbucks", "costa", "tim horton", "nando", "shake shack", "five guys",
    "hardee", "popeye", "taco bell", "dunkin", "krispy kreme",
    "carrefour", "spinneys", "lulu", "noon", "amazon",
    "marriott", "hilton", "hyatt", "sheraton", "rotana", "accor",
    "four seasons", "ritz carlton", "address hotel",
    "ikea", "h&m", "zara", "uniqlo", "gap", "forever 21",
    "fitness first", "gold's gym", "anytime fitness",
]


class GoogleMapsScraper:
    """Scrapes Google Maps using the Places API or headless browser fallback."""

    def __init__(self):
        self.api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        })
        LEADS_DIR.mkdir(parents=True, exist_ok=True)

    def search(self, category: str, area: str, limit: int = 20) -> list[dict]:
        """Search for businesses and return list of lead dicts."""
        query = f"{category} {area} Dubai"
        logger.info(f"🔍 Searching: '{query}' (limit: {limit})")

        if self.api_key:
            leads = self._search_places_api(query, category, area, limit)
        else:
            logger.warning("⚠️  No GOOGLE_MAPS_API_KEY — using demo/mock mode with sample data")
            leads = self._generate_mock_leads(category, area, limit)

        # Score and enrich each lead
        scored = []
        for i, lead in enumerate(leads):
            lead = self._enrich_social(lead)
            lead = self._score_lead(lead)
            scored.append(lead)
            logger.info(
                f"  [{i+1}/{len(leads)}] {lead['name']} | "
                f"⭐{lead['rating']} | "
                f"📱 IG:{lead['has_instagram']} FB:{lead['has_facebook']} | "
                f"Priority: {lead['priority_score']}"
            )
            time.sleep(0.3)  # Be polite

        return scored

    # ── Google Places API ──────────────────────────────────────────────────

    def _search_places_api(self, query: str, category: str, area: str, limit: int) -> list[dict]:
        """Use Google Places Text Search + Place Details APIs."""
        results = []
        url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        params = {
            "query": query,
            "key": self.api_key,
            "region": "ae",
            "language": "en",
        }

        pages_fetched = 0
        while len(results) < limit:
            resp = self.session.get(url, params=params, timeout=10)
            data = resp.json()

            if data.get("status") not in ("OK", "ZERO_RESULTS"):
                logger.error(f"Places API error: {data.get('status')} — {data.get('error_message', '')}")
                break

            for place in data.get("results", []):
                if len(results) >= limit:
                    break
                detail = self._get_place_details(place["place_id"])
                if detail:
                    detail["category"] = category
                    detail["area"] = area
                    detail["source"] = "google_places_api"
                    results.append(detail)
                time.sleep(0.5)

            next_token = data.get("next_page_token")
            if not next_token or len(results) >= limit:
                break

            pages_fetched += 1
            if pages_fetched >= 3:
                break

            time.sleep(2)  # Google requires a short wait before using next_page_token
            params = {"pagetoken": next_token, "key": self.api_key}

        return results

    def _get_place_details(self, place_id: str) -> Optional[dict]:
        """Fetch detailed info for a single place."""
        url = "https://maps.googleapis.com/maps/api/place/details/json"
        params = {
            "place_id": place_id,
            "fields": "name,formatted_phone_number,website,formatted_address,rating,user_ratings_total",
            "key": self.api_key,
        }
        try:
            resp = self.session.get(url, params=params, timeout=10)
            data = resp.json()
            if data.get("status") != "OK":
                return None
            r = data["result"]
            return {
                "place_id": place_id,
                "name": r.get("name", ""),
                "phone": r.get("formatted_phone_number", ""),
                "website": r.get("website", ""),
                "address": r.get("formatted_address", ""),
                "rating": r.get("rating", ""),
                "review_count": r.get("user_ratings_total", 0),
            }
        except Exception as e:
            logger.warning(f"Failed to get details for {place_id}: {e}")
            return None

    # ── Social Media Enrichment ────────────────────────────────────────────

    def _enrich_social(self, lead: dict) -> dict:
        """Check website for social media links."""
        lead.setdefault("has_instagram", False)
        lead.setdefault("has_facebook", False)

        website = lead.get("website", "")
        if not website:
            lead["has_website"] = False
            return lead

        lead["has_website"] = True

        try:
            resp = self.session.get(website, timeout=8, allow_redirects=True)
            html = resp.text.lower()

            for pattern in SOCIAL_PATTERNS["instagram"]:
                if re.search(pattern, html):
                    lead["has_instagram"] = True
                    break

            for pattern in SOCIAL_PATTERNS["facebook"]:
                if re.search(pattern, html):
                    lead["has_facebook"] = True
                    break

        except Exception:
            pass  # Website unreachable — assume no social

        return lead

    # ── Lead Scoring ──────────────────────────────────────────────────────

    def _score_lead(self, lead: dict) -> dict:
        """
        Priority score (0–100): higher = better opportunity.
        - No website: +40 (they need everything)
        - No Instagram: +25
        - No Facebook: +15
        - Has phone: +10 (can actually contact)
        - Low review count (<20): +10 (growing business)
        """
        score = 0

        if not lead.get("has_website"):
            score += 40
        if not lead.get("has_instagram"):
            score += 25
        if not lead.get("has_facebook"):
            score += 15
        if lead.get("phone"):
            score += 10

        review_count = int(lead.get("review_count") or 0)
        if review_count < 20:
            score += 10
        elif review_count < 50:
            score += 5

        # Social score: how established is their social presence (inverse of priority)
        social_score = 0
        if lead.get("has_website"):
            social_score += 40
        if lead.get("has_instagram"):
            social_score += 35
        if lead.get("has_facebook"):
            social_score += 25

        lead["social_score"] = social_score
        lead["priority_score"] = score
        return lead

    # ── Mock Data (no API key) ─────────────────────────────────────────────

    def _generate_mock_leads(self, category: str, area: str, limit: int) -> list[dict]:
        """Generate realistic mock leads for testing when no API key is set."""
        import random

        area_clean = area.replace(" ", "")
        category_title = category.title()

        sample_names = {
            "restaurants": [
                "Al Bayt Restaurant", "Zafran Dining", "Marina Grill House",
                "The Spice Route", "Blue Ocean Eatery", "Deira Kitchen",
                "Fusion Bites Dubai", "The Local Table", "Golden Fork Restaurant",
                "Saffron & Spice", "Harbour Kitchen", "The Garden Bistro",
            ],
            "gyms": [
                "Iron Core Fitness", "Peak Performance Gym", "Flex Studio Dubai",
                "Marina Fitness Club", "Power Zone Gym", "Elevate Training",
                "The Fit Factory", "CoreX Studio", "Body Temple Gym",
                "Pulse Fitness Center", "Elite Strength Club", "Urban Athletics",
            ],
            "salons": [
                "Glam Studio Dubai", "The Beauty Lounge", "Chic & Co Salon",
                "Marina Hair Studio", "Luxe Beauty Salon", "Style Society",
                "The Glow Room", "Bella Salon & Spa", "Trendy Cuts",
                "Polished Beauty Bar", "Hair & Co Dubai", "Radiance Salon",
            ],
            "clinics": [
                "HealthFirst Medical", "Marina Medical Centre", "Care Clinic Dubai",
                "Wellness Hub Clinic", "Vital Health Center", "Premier Medical",
                "The Health House", "CityMed Clinic", "Family Care Center",
                "MedPoint Clinic", "Restore Health Clinic", "Bay Medical",
            ],
        }

        names = sample_names.get(category.lower(), [
            f"{area} {category_title} {i}" for i in range(1, 13)
        ])
        random.shuffle(names)

        leads = []
        for i, name in enumerate(names[:limit]):
            has_website = random.random() > 0.4
            has_instagram = random.random() > 0.5 if has_website else random.random() > 0.7
            has_facebook = random.random() > 0.6

            leads.append({
                "place_id": f"mock_{i}_{area_clean}",
                "name": name,
                "phone": f"+971 5{random.randint(0,9)} {random.randint(100,999)} {random.randint(1000,9999)}",
                "website": f"https://www.{name.lower().replace(' ', '').replace('&', '')}.com" if has_website else "",
                "address": f"{random.randint(1,50)} {area} Dubai, UAE",
                "rating": round(random.uniform(3.5, 4.9), 1),
                "review_count": random.randint(5, 200),
                "category": category,
                "area": area,
                "has_website": has_website,
                "has_instagram": has_instagram,
                "has_facebook": has_facebook,
                "source": "mock_demo",
            })

        return leads

    # ── CSV Output ─────────────────────────────────────────────────────────

    def save_csv(self, leads: list[dict]) -> Path:
        """Save leads to raw_leads.csv, appending if file exists."""
        existing = []
        existing_ids = set()

        if RAW_LEADS_CSV.exists():
            with open(RAW_LEADS_CSV, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    existing.append(row)
                    existing_ids.add(row.get("place_id", ""))

        # Deduplicate by place_id
        new_leads = [l for l in leads if l.get("place_id", "") not in existing_ids]
        all_leads = existing + new_leads

        with open(RAW_LEADS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(all_leads)

        logger.info(f"✅ Saved {len(new_leads)} new leads to {RAW_LEADS_CSV} ({len(all_leads)} total)")
        return RAW_LEADS_CSV


def run_scraper(category: str, area: str, limit: int = 20) -> list[dict]:
    """Entry point: search, score, and save leads."""
    scraper = GoogleMapsScraper()
    leads = scraper.search(category, area, limit)
    scraper.save_csv(leads)
    return leads


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Scrape Google Maps for Dubai businesses")
    parser.add_argument("--category", default="restaurants", help="Business category")
    parser.add_argument("--area", default="Dubai Marina", help="Area in Dubai")
    parser.add_argument("--limit", type=int, default=20, help="Max results")
    args = parser.parse_args()

    leads = run_scraper(args.category, args.area, args.limit)
    print(f"\nFound {len(leads)} leads. Top 5 by priority:")
    for lead in sorted(leads, key=lambda x: x.get("priority_score", 0), reverse=True)[:5]:
        print(f"  - {lead['name']} (priority: {lead['priority_score']}, phone: {lead['phone']})")
