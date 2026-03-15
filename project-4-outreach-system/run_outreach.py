"""
Module 5 — Master Pipeline Runner
Runs the full Dubai business outreach pipeline:
  scrape → qualify → generate samples → draft messages → report

Usage:
    python run_outreach.py --category "restaurants" --area "Dubai Marina" --limit 20
    python run_outreach.py --category "gyms" --area "JBR" --limit 10
    python run_outreach.py --category "salons" --area "Downtown Dubai" --limit 15
"""
import argparse
import csv
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

LEADS_DIR = Path(__file__).parent / "leads"
TEST_OUTPUT_DIR = Path(__file__).parent / "test_output"


def print_banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║   🇦🇪  Dubai Business Outreach System  🤖                  ║
║   Find leads → Qualify → Generate posts → Draft messages  ║
╚══════════════════════════════════════════════════════════╝
""")


def print_step(step: int, total: int, title: str):
    print(f"\n{'─'*60}")
    print(f"  STEP {step}/{total}: {title}")
    print(f"{'─'*60}")


def generate_report(
    category: str,
    area: str,
    raw_leads: list,
    qualified_leads: list,
    samples: dict,
    outreach_rows: list,
    elapsed: float,
) -> str:
    """Generate a summary report."""
    with_samples = sum(1 for r in outreach_rows if r.get("has_samples"))
    without_samples = len(outreach_rows) - with_samples

    # Get top 3 leads
    top_leads = sorted(
        qualified_leads,
        key=lambda x: int(x.get("priority_score", 0)),
        reverse=True,
    )[:3]

    report_lines = [
        "=" * 65,
        f"🏁 OUTREACH PIPELINE COMPLETE — {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "=" * 65,
        f"  Category: {category}",
        f"  Area:     {area} Dubai",
        f"  Runtime:  {elapsed:.1f} seconds",
        "",
        "📊 RESULTS:",
        f"  Raw leads scraped:      {len(raw_leads)}",
        f"  Qualified leads:        {len(qualified_leads)}",
        f"  Posts generated:        {len(samples)} businesses × 3 posts",
        f"  Messages drafted:       {len(outreach_rows)}",
        f"    ✅ With sample posts: {with_samples}",
        f"    📋 Intro only:        {without_samples}",
        "",
        "🏆 TOP LEADS (by opportunity score):",
    ]

    for i, lead in enumerate(top_leads, 1):
        has_ig = "✅" if lead.get("has_instagram") in (True, "True", "true") else "❌"
        has_fb = "✅" if lead.get("has_facebook") in (True, "True", "true") else "❌"
        has_web = "✅" if lead.get("has_website") in (True, "True", "true") else "❌"
        report_lines.append(
            f"  {i}. {lead['name']:<35} | "
            f"⭐{lead.get('rating', '?')} | "
            f"IG:{has_ig} FB:{has_fb} Web:{has_web} | "
            f"Score: {lead.get('priority_score', 0)}"
        )

    report_lines += [
        "",
        "📁 OUTPUT FILES:",
        f"  leads/raw_leads.csv          — All scraped businesses",
        f"  leads/qualified_leads.csv    — Filtered, scored leads",
        f"  leads/samples/<name>/        — Generated post samples",
        f"  leads/outreach_messages.csv  — Drafted WhatsApp messages",
        "",
        "💡 NEXT STEPS:",
        "  1. Open leads/outreach_messages.csv",
        "  2. Review each drafted message",
        "  3. Personalize if needed",
        "  4. Send via WhatsApp Web or WhatsApp Business",
        "  5. Track responses in a CRM (or simple spreadsheet)",
        "",
        "💰 MONETIZATION TIP:",
        "  Target: 3-5% response rate = 1-2 calls per 50 messages",
        "  Close rate: 20-30% of calls = 1 client per 200 messages",
        "  Revenue: AED 500-2000/month per client",
        "=" * 65,
    ]

    return "\n".join(report_lines)


def save_report(report: str, category: str, area: str) -> Path:
    """Save report to test_output/."""
    TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    area_clean = area.replace(" ", "_")
    filename = f"report_{category}_{area_clean}_{timestamp}.txt"
    filepath = TEST_OUTPUT_DIR / filename
    filepath.write_text(report, encoding="utf-8")
    return filepath


def copy_outputs_to_test(category: str, area: str):
    """Copy key outputs to test_output/ for review."""
    import shutil
    TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    area_clean = area.replace(" ", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for src in [
        LEADS_DIR / "raw_leads.csv",
        LEADS_DIR / "qualified_leads.csv",
        LEADS_DIR / "outreach_messages.csv",
    ]:
        if src.exists():
            dst = TEST_OUTPUT_DIR / f"{src.stem}_{category}_{area_clean}_{timestamp}{src.suffix}"
            shutil.copy2(src, dst)


def main():
    print_banner()

    parser = argparse.ArgumentParser(
        description="Dubai Business Outreach Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_outreach.py --category "restaurants" --area "Dubai Marina" --limit 20
  python run_outreach.py --category "gyms" --area "JBR" --limit 10
  python run_outreach.py --category "salons" --area "Downtown Dubai" --limit 15
  python run_outreach.py --category "clinics" --area "Business Bay" --limit 20
        """,
    )
    parser.add_argument("--category", required=True, help="Business category (e.g., restaurants, gyms, salons)")
    parser.add_argument("--area", required=True, help="Dubai area (e.g., Dubai Marina, JBR, Downtown Dubai)")
    parser.add_argument("--limit", type=int, default=20, help="Max businesses to scrape (default: 20)")
    parser.add_argument("--skip-scrape", action="store_true", help="Skip scraping, use existing raw_leads.csv")
    parser.add_argument("--skip-samples", action="store_true", help="Skip sample generation")
    parser.add_argument("--save-report", action="store_true", help="Save report to test_output/")

    args = parser.parse_args()

    start_time = time.time()

    # ── Step 1: Scrape ─────────────────────────────────────────────────
    print_step(1, 4, f"Scraping '{args.category}' businesses in '{args.area}'")

    if args.skip_scrape and (LEADS_DIR / "raw_leads.csv").exists():
        logger.info("⏭️  Skipping scrape — using existing raw_leads.csv")
        raw_leads = []
        with open(LEADS_DIR / "raw_leads.csv", newline="", encoding="utf-8") as f:
            raw_leads = list(csv.DictReader(f))
        logger.info(f"   Loaded {len(raw_leads)} existing leads")
    else:
        from scraper import run_scraper
        raw_leads = run_scraper(args.category, args.area, args.limit)

    if not raw_leads:
        logger.error("❌ No leads found. Exiting.")
        sys.exit(1)

    # ── Step 2: Qualify ────────────────────────────────────────────────
    print_step(2, 4, "Qualifying leads")
    from qualifier import run_qualifier, print_summary
    qualified_leads = run_qualifier()
    print_summary(qualified_leads)

    if not qualified_leads:
        logger.warning("⚠️  No qualified leads after filtering.")

    # ── Step 3: Generate Samples ───────────────────────────────────────
    if not args.skip_samples and qualified_leads:
        print_step(3, 4, "Generating sample social media posts (Ollama llama3.2)")
        from sample_generator import run_sample_generator
        samples = run_sample_generator(limit=args.limit)
    else:
        if args.skip_samples:
            logger.info("⏭️  Skipping sample generation")
        samples = {}

    # ── Step 4: Draft Messages ─────────────────────────────────────────
    print_step(4, 4, "Drafting WhatsApp outreach messages")
    from outreach import run_outreach_drafter, print_sample_message
    outreach_rows = run_outreach_drafter(limit=args.limit)
    print_sample_message(outreach_rows)

    # ── Final Report ───────────────────────────────────────────────────
    elapsed = time.time() - start_time
    report = generate_report(
        args.category,
        args.area,
        raw_leads,
        qualified_leads,
        samples,
        outreach_rows,
        elapsed,
    )

    print(f"\n{report}")

    # Save outputs
    if args.save_report or True:  # Always save for test runs
        report_path = save_report(report, args.category, args.area)
        copy_outputs_to_test(args.category, args.area)
        logger.info(f"\n📁 Report saved to: {report_path}")


if __name__ == "__main__":
    main()
