"""
Module 2 — Lead Qualifier
Reads raw_leads.csv, filters and scores leads, outputs qualified_leads.csv.

Qualification criteria:
- Must have a phone number
- Must not be a chain/franchise
- Must have a Google rating
- Priority: low social presence = high opportunity
"""
import csv
import logging
import re
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

LEADS_DIR = Path(__file__).parent / "leads"
RAW_LEADS_CSV = LEADS_DIR / "raw_leads.csv"
QUALIFIED_LEADS_CSV = LEADS_DIR / "qualified_leads.csv"

# Chains/franchises to skip (partial match, lowercase)
CHAIN_KEYWORDS = [
    "mcdonald", "kfc", "burger king", "subway", "pizza hut", "domino",
    "starbucks", "costa coffee", "tim horton", "nando", "shake shack",
    "five guys", "hardee", "popeye", "taco bell", "dunkin", "krispy kreme",
    "carrefour", "spinneys", "lulu hypermarket", "noon", "amazon",
    "marriott", "hilton", "hyatt", "sheraton", "rotana hotel", "accor",
    "four seasons", "ritz carlton", "address hotel",
    "ikea", "h&m", "zara", "uniqlo", "gap", "forever 21",
    "fitness first", "gold's gym", "anytime fitness",
    "snap fitness", "curves", "f45",
]

# Minimum quality thresholds
MIN_RATING = 3.0
MIN_PRIORITY_SCORE = 20  # At least some opportunity

QUALIFIED_FIELDNAMES = [
    "name", "phone", "website", "address", "rating", "review_count",
    "category", "area", "has_instagram", "has_facebook", "has_website",
    "social_score", "priority_score", "place_id", "source",
    "disqualify_reason",
]


def is_chain(name: str) -> bool:
    """Return True if the business name matches a known chain/franchise."""
    name_lower = name.lower()
    for keyword in CHAIN_KEYWORDS:
        if keyword in name_lower:
            return True
    return False


def qualify_lead(lead: dict) -> tuple[bool, str]:
    """
    Check if a lead qualifies. Returns (qualified, reason_if_not).
    """
    name = lead.get("name", "").strip()
    phone = lead.get("phone", "").strip()
    rating = lead.get("rating", "")
    priority_score = int(lead.get("priority_score", 0))

    # Must have phone number
    if not phone:
        return False, "no_phone"

    # Must have a name
    if not name:
        return False, "no_name"

    # Must not be a chain
    if is_chain(name):
        return False, "chain_franchise"

    # Must have a rating (real business on Google)
    try:
        rating_val = float(rating)
        if rating_val < MIN_RATING:
            return False, f"low_rating_{rating_val}"
    except (TypeError, ValueError):
        return False, "no_rating"

    # Must have meaningful opportunity score
    if priority_score < MIN_PRIORITY_SCORE:
        return False, "low_opportunity_strong_social"

    return True, ""


def run_qualifier(raw_csv: Path = RAW_LEADS_CSV) -> list[dict]:
    """Read raw leads, qualify them, save and return qualified leads."""
    if not raw_csv.exists():
        logger.error(f"❌ Raw leads file not found: {raw_csv}")
        return []

    with open(raw_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        raw_leads = list(reader)

    logger.info(f"📋 Qualifying {len(raw_leads)} raw leads...")

    qualified = []
    disqualified = []
    reasons = {}

    for lead in raw_leads:
        ok, reason = qualify_lead(lead)
        if ok:
            lead["disqualify_reason"] = ""
            qualified.append(lead)
        else:
            lead["disqualify_reason"] = reason
            disqualified.append(lead)
            reasons[reason] = reasons.get(reason, 0) + 1

    # Sort by priority score (highest first)
    qualified.sort(key=lambda x: int(x.get("priority_score", 0)), reverse=True)

    # Save qualified leads
    LEADS_DIR.mkdir(parents=True, exist_ok=True)
    with open(QUALIFIED_LEADS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=QUALIFIED_FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(qualified)

    logger.info(f"✅ Qualified: {len(qualified)} | Disqualified: {len(disqualified)}")
    if reasons:
        logger.info(f"   Disqualification reasons: {reasons}")
    logger.info(f"   Saved to: {QUALIFIED_LEADS_CSV}")

    return qualified


def print_summary(leads: list[dict]) -> None:
    """Print a quick summary of qualified leads."""
    if not leads:
        print("No qualified leads found.")
        return

    print(f"\n{'='*60}")
    print(f"QUALIFIED LEADS SUMMARY ({len(leads)} total)")
    print(f"{'='*60}")
    for i, lead in enumerate(leads[:10], 1):
        has_ig = "📸" if lead.get("has_instagram") in (True, "True", "true") else "❌"
        has_fb = "👍" if lead.get("has_facebook") in (True, "True", "true") else "❌"
        has_web = "🌐" if lead.get("has_website") in (True, "True", "true") else "❌"
        print(
            f"  {i:2}. {lead['name']:<30} | "
            f"⭐{lead.get('rating', '?')} | "
            f"{has_ig}IG {has_fb}FB {has_web}Web | "
            f"Priority: {lead.get('priority_score', 0)}"
        )
    if len(leads) > 10:
        print(f"  ... and {len(leads) - 10} more")


if __name__ == "__main__":
    leads = run_qualifier()
    print_summary(leads)
