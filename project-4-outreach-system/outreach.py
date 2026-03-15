"""
Module 4 — WhatsApp Message Drafter
For each qualified lead with generated samples, drafts a personalized WhatsApp message.
IMPORTANT: Does NOT auto-send — saves drafts for manual review.
Output: leads/outreach_messages.csv
"""
import csv
import logging
import re
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

LEADS_DIR = Path(__file__).parent / "leads"
QUALIFIED_LEADS_CSV = LEADS_DIR / "qualified_leads.csv"
SAMPLES_DIR = LEADS_DIR / "samples"
OUTREACH_CSV = LEADS_DIR / "outreach_messages.csv"

OUTREACH_FIELDNAMES = [
    "business_name",
    "phone",
    "area",
    "category",
    "rating",
    "priority_score",
    "message",
    "message_length",
    "has_samples",
    "generated_at",
]

MESSAGE_TEMPLATE = """Hi {business_name} 👋

I noticed your business on Google and thought I'd create some free sample social media posts for you — no strings attached.

Here are 3 posts I made specifically for {business_name}:

━━━━━━━━━━━━━━━━━━━━
📱 POST 1 — Engagement
━━━━━━━━━━━━━━━━━━━━
{post_1}

━━━━━━━━━━━━━━━━━━━━
🎯 POST 2 — Promotion
━━━━━━━━━━━━━━━━━━━━
{post_2}

━━━━━━━━━━━━━━━━━━━━
✨ POST 3 — Brand Story
━━━━━━━━━━━━━━━━━━━━
{post_3}

I help Dubai businesses grow on Instagram and LinkedIn with AI-generated content — starting from AED 500/month.

Interested? Happy to send a full month free so you can see the quality. 🚀

- Rayan"""

# Shorter version when no samples are available
SHORT_MESSAGE_TEMPLATE = """Hi {business_name} 👋

I noticed your business on Google and I specialize in helping Dubai businesses grow on Instagram and LinkedIn with professional AI-generated content.

I'd love to create 3 free sample posts for {business_name} — no commitment, just want to show you the quality.

Would that be useful? I can have them ready within 24 hours.

Starting from AED 500/month for a full content package. Happy to discuss!

- Rayan"""


def safe_folder_name(name: str) -> str:
    """Convert business name to safe folder name (must match sample_generator.py)."""
    clean = re.sub(r"[^\w\s-]", "", name)
    clean = re.sub(r"\s+", "_", clean.strip())
    return clean[:50]


def load_samples_for_business(business_name: str) -> dict[str, str]:
    """Load generated post samples for a business. Returns {post_type: content}."""
    folder = SAMPLES_DIR / safe_folder_name(business_name)
    if not folder.exists():
        return {}

    samples = {}
    for filepath in sorted(folder.glob("post_*.txt")):
        # Extract type from filename: post_1_engagement.txt → engagement
        parts = filepath.stem.split("_", 2)
        if len(parts) >= 3:
            post_key = f"post_{parts[1]}"  # post_1, post_2, post_3
        else:
            post_key = filepath.stem
        samples[post_key] = filepath.read_text(encoding="utf-8").strip()

    return samples


def draft_message(lead: dict, samples: dict[str, str]) -> tuple[str, bool]:
    """
    Draft a WhatsApp message for a lead.
    Returns (message_text, has_samples).
    """
    name = lead.get("name", "there")

    if samples and len(samples) >= 3:
        posts = list(samples.values())
        message = MESSAGE_TEMPLATE.format(
            business_name=name,
            post_1=posts[0],
            post_2=posts[1],
            post_3=posts[2],
        )
        return message, True
    else:
        # No samples yet — use shorter intro message
        message = SHORT_MESSAGE_TEMPLATE.format(business_name=name)
        return message, False


def format_phone_for_whatsapp(phone: str) -> str:
    """Clean phone number for WhatsApp (remove spaces, dashes, etc.)."""
    if not phone:
        return ""
    # Remove everything except + and digits
    clean = re.sub(r"[^\d+]", "", phone)
    # UAE numbers: ensure starts with +971
    if clean.startswith("05") or clean.startswith("5"):
        digits = re.sub(r"^\+?971|^0", "", clean)
        clean = f"+971{digits}"
    return clean


def run_outreach_drafter(
    qualified_csv: Path = QUALIFIED_LEADS_CSV,
    limit: int = None,
) -> list[dict]:
    """
    Draft outreach messages for all qualified leads.
    Returns list of outreach dicts.
    """
    if not qualified_csv.exists():
        logger.error(f"❌ Qualified leads not found: {qualified_csv}")
        return []

    with open(qualified_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        leads = list(reader)

    if not leads:
        logger.warning("No qualified leads to draft messages for.")
        return []

    if limit:
        leads = leads[:limit]

    logger.info(f"✉️  Drafting outreach messages for {len(leads)} leads...")

    outreach_rows = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    for i, lead in enumerate(leads, 1):
        name = lead.get("name", "Unknown")
        phone = lead.get("phone", "")

        # Load samples
        samples = load_samples_for_business(name)
        message, has_samples = draft_message(lead, samples)

        # Clean phone for WhatsApp
        wa_phone = format_phone_for_whatsapp(phone)

        row = {
            "business_name": name,
            "phone": wa_phone,
            "area": lead.get("area", ""),
            "category": lead.get("category", ""),
            "rating": lead.get("rating", ""),
            "priority_score": lead.get("priority_score", 0),
            "message": message,
            "message_length": len(message),
            "has_samples": has_samples,
            "generated_at": now,
        }
        outreach_rows.append(row)

        sample_status = "✅ with samples" if has_samples else "📋 intro only"
        logger.info(f"  [{i}/{len(leads)}] {name} — {sample_status} | {wa_phone}")

    # Save to CSV
    LEADS_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTREACH_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTREACH_FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(outreach_rows)

    with_samples = sum(1 for r in outreach_rows if r["has_samples"])
    logger.info(f"\n✅ Drafted {len(outreach_rows)} messages ({with_samples} with samples)")
    logger.info(f"   Saved to: {OUTREACH_CSV}")
    logger.info(f"\n⚠️  REVIEW REQUIRED — Messages saved for manual review. Do NOT auto-send.")

    return outreach_rows


def print_sample_message(outreach_rows: list[dict]) -> None:
    """Print a sample drafted message for review."""
    if not outreach_rows:
        return

    # Find best example (with samples)
    sample = next((r for r in outreach_rows if r.get("has_samples")), outreach_rows[0])

    print(f"\n{'='*65}")
    print(f"SAMPLE DRAFTED MESSAGE — {sample['business_name']}")
    print(f"Phone: {sample['phone']}")
    print(f"{'='*65}")
    # Truncate long messages for display
    msg = sample["message"]
    if len(msg) > 1500:
        msg = msg[:1500] + "\n\n[... message continues ...]"
    print(msg)
    print(f"{'='*65}")
    print(f"Message length: {sample['message_length']} chars | Has samples: {sample['has_samples']}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Draft WhatsApp outreach messages for qualified leads")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of messages to draft")
    args = parser.parse_args()

    rows = run_outreach_drafter(limit=args.limit)
    print_sample_message(rows)
