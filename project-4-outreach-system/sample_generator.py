"""
Module 3 — Sample Content Generator
For each qualified lead, generates 3 tailored social media posts using Ollama llama3.2.
Saves posts to leads/samples/<business_name>/post_1.txt, post_2.txt, post_3.txt
"""
import csv
import logging
import re
import sys
import time
from pathlib import Path

from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv(Path(__file__).parent / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

LEADS_DIR = Path(__file__).parent / "leads"
QUALIFIED_LEADS_CSV = LEADS_DIR / "qualified_leads.csv"
SAMPLES_DIR = LEADS_DIR / "samples"

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# Post type definitions
POST_TYPES = [
    {
        "id": "engagement",
        "label": "Engagement Post",
        "instruction": "Write an engaging Instagram/LinkedIn post that invites customers to comment or share. Use a question or poll-style hook. Include 2-3 relevant emojis and 3-5 hashtags.",
    },
    {
        "id": "promo",
        "label": "Promotional Post",
        "instruction": "Write a promotional post announcing a special offer, new menu/service, or highlight a bestseller. Create urgency. Include 2-3 relevant emojis and 3-5 hashtags.",
    },
    {
        "id": "story",
        "label": "Brand Story Post",
        "instruction": "Write a brand story or behind-the-scenes post that humanizes the business. Make it warm, authentic, and relatable. Include 2-3 relevant emojis and 3-5 hashtags.",
    },
]


def safe_folder_name(name: str) -> str:
    """Convert business name to a safe folder name."""
    clean = re.sub(r"[^\w\s-]", "", name)
    clean = re.sub(r"\s+", "_", clean.strip())
    return clean[:50]


def generate_post(
    client: OpenAI,
    business_name: str,
    business_type: str,
    area: str,
    rating: str,
    post_type: dict,
) -> str:
    """Generate a single social media post using Ollama."""
    system_prompt = """You are an expert social media content creator specializing in Dubai businesses.
You create engaging, professional, and culturally appropriate content for Instagram and LinkedIn.
Write posts that feel authentic — not overly salesy. Keep them concise (150-200 words max).
Always include the business name naturally in the post."""

    user_prompt = f"""Create a social media post for this Dubai business:

Business Name: {business_name}
Type: {business_type}
Location: {area}, Dubai
Google Rating: {rating}/5

Post Type: {post_type['label']}
Instructions: {post_type['instruction']}

Important: The post should feel written by the business owner, not an agency. Make it personal and authentic."""

    try:
        response = client.chat.completions.create(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.85,
            max_tokens=400,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.warning(f"LLM error for {business_name}: {e}")
        return f"[Post generation failed: {e}]"


def generate_samples_for_lead(client: OpenAI, lead: dict) -> dict[str, str]:
    """Generate 3 posts for a single lead. Returns {post_id: content}."""
    name = lead.get("name", "Unknown Business")
    category = lead.get("category", "business")
    area = lead.get("area", "Dubai")
    rating = lead.get("rating", "4.0")

    samples = {}
    for post_type in POST_TYPES:
        logger.info(f"  Generating {post_type['label']} for {name}...")
        content = generate_post(client, name, category, area, rating, post_type)
        samples[post_type["id"]] = content
        time.sleep(0.5)  # Small delay between LLM calls

    return samples


def save_samples(business_name: str, samples: dict[str, str]) -> Path:
    """Save posts to leads/samples/<business_name>/ directory."""
    folder = SAMPLES_DIR / safe_folder_name(business_name)
    folder.mkdir(parents=True, exist_ok=True)

    for i, (post_type, content) in enumerate(samples.items(), 1):
        filepath = folder / f"post_{i}_{post_type}.txt"
        filepath.write_text(content, encoding="utf-8")

    return folder


def run_sample_generator(qualified_csv: Path = QUALIFIED_LEADS_CSV, limit: int = None) -> dict[str, dict]:
    """
    Generate samples for all qualified leads.
    Returns {business_name: {post_id: content}}
    """
    if not qualified_csv.exists():
        logger.error(f"❌ Qualified leads not found: {qualified_csv}")
        return {}

    with open(qualified_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        leads = list(reader)

    if not leads:
        logger.warning("No qualified leads to generate samples for.")
        return {}

    if limit:
        leads = leads[:limit]

    # Initialize Ollama client
    client = OpenAI(
        base_url=OLLAMA_BASE_URL,
        api_key="ollama",
    )

    # Test Ollama connectivity
    logger.info(f"🤖 Connecting to Ollama ({OLLAMA_MODEL}) at {OLLAMA_BASE_URL}...")
    try:
        test = client.chat.completions.create(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": "Say 'ready' in one word."}],
            max_tokens=10,
        )
        logger.info(f"✅ Ollama connected: {test.choices[0].message.content.strip()}")
    except Exception as e:
        logger.error(f"❌ Cannot connect to Ollama: {e}")
        logger.error("Make sure Ollama is running: ollama serve")
        sys.exit(1)

    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    all_samples = {}

    logger.info(f"\n📝 Generating posts for {len(leads)} businesses...")
    for i, lead in enumerate(leads, 1):
        name = lead.get("name", "Unknown")
        logger.info(f"\n[{i}/{len(leads)}] {name}")
        samples = generate_samples_for_lead(client, lead)
        folder = save_samples(name, samples)
        all_samples[name] = samples
        logger.info(f"  ✅ Saved to {folder}")

    logger.info(f"\n🎉 Generated samples for {len(all_samples)} businesses in {SAMPLES_DIR}")
    return all_samples


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate sample social media posts for leads")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of businesses to process")
    args = parser.parse_args()

    samples = run_sample_generator(limit=args.limit)
    print(f"\nGenerated samples for {len(samples)} businesses.")
    if samples:
        first_name = next(iter(samples))
        first_posts = samples[first_name]
        print(f"\nSample posts for '{first_name}':")
        for post_type, content in first_posts.items():
            print(f"\n--- {post_type.upper()} ---")
            print(content[:300] + "..." if len(content) > 300 else content)
