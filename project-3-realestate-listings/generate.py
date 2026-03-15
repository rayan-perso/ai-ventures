#!/usr/bin/env python3
"""
Dubai Real Estate Listing Generator — Main Entry Point

Generates platform-ready listing copy (English + Arabic) for:
  Property Finder, Bayut, Dubizzle, Instagram, WhatsApp brief, Email

Usage:
  # Interactive mode — prompts you for property details
  python generate.py

  # From a JSON input file
  python generate.py --input property.json

  # Specific platforms only
  python generate.py --input property.json --platforms property_finder bayut instagram_caption

  # Bilingual (English + Arabic)
  python generate.py --input property.json --language both

  # Batch: process a folder of property JSON files
  python generate.py --batch ./properties/ --language both
"""
import json
import logging
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import Config
from listing_engine import PropertyInput, GeneratedListing, generate_listing
from dubai_knowledge import PLATFORM_CONFIGS, get_neighbourhood
from export import export_text, export_excel, export_json

console = Console()

DEFAULT_PLATFORMS = ["property_finder", "bayut", "dubizzle", "instagram_caption", "whatsapp_brief"]


def setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.WARNING,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def load_property(path: str) -> PropertyInput:
    p = Path(path)
    if not p.exists():
        console.print(f"[red]File not found: {path}[/red]")
        sys.exit(1)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return PropertyInput(**data)
    except Exception as e:
        console.print(f"[red]Invalid property file: {e}[/red]")
        sys.exit(1)


def interactive_property_input() -> PropertyInput:
    """Guided prompts to enter a property — no JSON file needed."""
    console.print(Panel("[bold cyan]Property Details[/bold cyan]", expand=False))

    prop_type = Prompt.ask(
        "Property type",
        choices=["apartment", "villa", "townhouse", "penthouse", "studio", "office"],
        default="apartment",
    )
    bedrooms = Prompt.ask("Bedrooms (0 = studio)", default="2")
    try:
        bedrooms = int(bedrooms)
    except ValueError:
        bedrooms = bedrooms  # keep as string if "6+"

    bathrooms = Prompt.ask("Bathrooms", default="2")
    try:
        bathrooms = int(bathrooms)
    except ValueError:
        bathrooms = bathrooms

    size = IntPrompt.ask("Size (sqft)")
    listing_type = Prompt.ask("Listing type", choices=["sale", "rent"], default="sale")

    price = IntPrompt.ask("Price (AED)" if listing_type == "sale" else "Asking price AED (for sale reference)")
    annual_rent = None
    cheques = None
    if listing_type == "rent":
        annual_rent = IntPrompt.ask("Annual rent (AED)")
        cheques = IntPrompt.ask("Cheques accepted", default=4)

    location = Prompt.ask("Location / Community (e.g. Dubai Marina)")
    building = Prompt.ask("Building name (optional)", default="")
    floor = Prompt.ask("Floor (e.g. High floor, 15th) (optional)", default="")
    view = Prompt.ask("View (e.g. Sea view, Marina view) (optional)", default="")
    furnished = Prompt.ask("Furnished?", choices=["furnished", "unfurnished", "part_furnished"], default="unfurnished")
    parking = IntPrompt.ask("Parking spaces", default=1)
    balcony = Confirm.ask("Balcony?", default=True)
    maid_room = Confirm.ask("Maid's room?", default=False)

    amenities_raw = Prompt.ask("Amenities (comma-separated, e.g. Pool, Gym, Concierge)", default="Pool, Gym")
    amenities = [a.strip() for a in amenities_raw.split(",") if a.strip()]

    available = Prompt.ask("Available from (e.g. Immediately, 1 June 2026)", default="Immediately")
    rera = Prompt.ask("RERA number (optional)", default="")
    agent_name = Prompt.ask("Agent name (optional)", default="")
    agent_phone = Prompt.ask("Agent phone (optional)", default="")
    agency_name = Prompt.ask("Agency name (optional)", default="")

    language = Prompt.ask("Language", choices=["en", "ar", "both"], default="en")

    return PropertyInput(
        property_type=prop_type,
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        size_sqft=size,
        price_aed=price,
        location=location,
        building_name=building or None,
        floor=floor or None,
        view=view or None,
        furnished=furnished,
        parking=parking,
        balcony=balcony,
        maid_room=maid_room,
        amenities=amenities,
        listing_type=listing_type,
        annual_rent_aed=annual_rent,
        cheques=cheques,
        available_from=available or None,
        rera_number=rera or None,
        agent_name=agent_name or None,
        agent_phone=agent_phone or None,
        agency_name=agency_name or None,
        language=language,
    )


def run_generation(prop: PropertyInput, platforms: list[str], output_dir: Path) -> list[GeneratedListing]:
    listings: list[GeneratedListing] = []
    total_cost = 0.0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for platform in platforms:
            lang_label = prop.language.upper() if prop.language != "both" else "EN+AR"
            task = progress.add_task(
                f"[cyan]{platform.replace('_', ' ').title()}[/cyan] [{lang_label}]...",
                total=None,
            )
            try:
                listing = generate_listing(prop, platform, Config)
                listings.append(listing)
                total_cost += listing.cost_usd
                progress.update(task, description=f"[green]✓[/green] {platform.replace('_', ' ').title()} — ${listing.cost_usd:.4f}")
            except Exception as e:
                progress.update(task, description=f"[red]✗[/red] {platform}: {e}")
                console.print(f"[red]Failed to generate {platform}: {e}[/red]")

    return listings, total_cost


@click.command()
@click.option("--input", "input_file", default=None, help="Property JSON file (skips interactive prompts)")
@click.option(
    "--platforms", multiple=True,
    default=None,
    help=f"Platforms to generate for. Available: {', '.join(PLATFORM_CONFIGS.keys())}",
)
@click.option("--language", default=None, type=click.Choice(["en", "ar", "both"]))
@click.option("--batch", default=None, help="Directory of property JSON files for batch processing")
@click.option("--output-dir", default=None, help="Output directory (default: ./output/<property_slug>/)")
@click.option("--verbose", "-v", is_flag=True)
def main(input_file, platforms, language, batch, output_dir, verbose):
    """Generate polished real estate listings for Dubai property portals."""
    setup_logging(verbose)
    Config.validate()

    console.print(Panel.fit(
        "[bold cyan]Dubai Real Estate Listing Generator[/bold cyan]\n"
        f"[dim]Agency:[/dim] [bold]{Config.AGENCY_NAME}[/bold]   "
        f"[dim]LLM:[/dim] {Config.active_provider()} / {Config.OPENAI_MODEL}",
        border_style="cyan",
    ))

    if batch:
        _run_batch(batch, platforms, language, output_dir, verbose)
        return

    # Single property
    if input_file:
        prop = load_property(input_file)
    else:
        prop = interactive_property_input()

    if language:
        prop.language = language

    active_platforms = list(platforms) if platforms else DEFAULT_PLATFORMS

    # Output dir
    slug = prop.location.lower().replace(" ", "_").replace(",", "")[:30]
    out_dir = Path(output_dir) if output_dir else Config.OUTPUT_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    console.print(f"\nGenerating {len(active_platforms)} listing(s) × {prop.language.upper()} for [bold]{prop.location}[/bold]\n")

    listings, total_cost = run_generation(prop, active_platforms, out_dir)

    if not listings:
        console.print("[red]No listings generated.[/red]")
        sys.exit(1)

    # Export
    text_path = export_text(listings, out_dir / "listings.txt")
    excel_path = export_excel(listings, out_dir / "listings.xlsx")
    json_path = export_json(listings, out_dir / "listings.json")

    # Summary table
    table = Table(title=f"Generated {len(listings)} Listing(s)", show_lines=False)
    table.add_column("Platform", style="cyan")
    table.add_column("Language", style="dim")
    table.add_column("Title (preview)", style="white", max_width=50)
    table.add_column("Chars", justify="right")
    table.add_column("Cost", justify="right", style="dim")

    for l in listings:
        title_preview = l.title[:47] + "..." if len(l.title) > 50 else l.title
        table.add_row(
            l.platform.replace("_", " ").title(),
            l.language.upper(),
            title_preview or "[italic](no title)[/italic]",
            str(l.char_count),
            f"${l.cost_usd:.4f}",
        )

    console.print(table)
    console.print(f"\n[bold green]Total API cost:[/bold green] ${total_cost:.4f}")
    console.print(f"\n[bold]Output:[/bold]")
    console.print(f"  📝 Listings:  {text_path}")
    console.print(f"  📊 Excel:     {excel_path}")
    console.print(f"  📦 JSON:      {json_path}")


def _run_batch(batch_dir: str, platforms, language, output_dir, verbose):
    """Process a folder of property JSON files."""
    batch_path = Path(batch_dir)
    files = list(batch_path.glob("*.json"))
    if not files:
        console.print(f"[red]No JSON files found in {batch_dir}[/red]")
        sys.exit(1)

    console.print(f"[cyan]Batch mode:[/cyan] {len(files)} properties")
    active_platforms = list(platforms) if platforms else DEFAULT_PLATFORMS

    all_listings = []
    for f in files:
        console.print(f"\n[bold]Processing:[/bold] {f.name}")
        prop = load_property(str(f))
        if language:
            prop.language = language

        slug = f.stem
        out_dir = Path(output_dir) if output_dir else Config.OUTPUT_DIR / "batch" / slug
        out_dir.mkdir(parents=True, exist_ok=True)

        listings, cost = run_generation(prop, active_platforms, out_dir)
        all_listings.extend(listings)

        export_text(listings, out_dir / "listings.txt")
        export_excel(listings, out_dir / "listings.xlsx")
        export_json(listings, out_dir / "listings.json")

    console.print(f"\n[bold green]Batch complete.[/bold green] {len(all_listings)} total listings generated.")


if __name__ == "__main__":
    main()
