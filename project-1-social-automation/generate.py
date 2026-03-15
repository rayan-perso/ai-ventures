#!/usr/bin/env python3
"""
AI Social Media Content Engine — Main Entry Point

Usage:
  python generate.py --brand brands/example_client.json --weeks 2
  python generate.py --brand brands/example_client.json --weeks 4 --platforms instagram linkedin
  python generate.py --brand brands/example_client.json --weeks 2 --push-buffer
  python generate.py --brand brands/example_client.json --weeks 1 --dry-run
"""
import json
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich import print as rprint

from config import Config
from content_engine import GeneratedPost, generate_post, plan_content_calendar
from platforms import get_platform
from scheduler import (
    posts_to_dataframe,
    export_csv,
    export_buffer_csv,
    export_json,
    push_to_buffer,
)
import llm

console = Console()


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def load_brand(brand_path: str) -> dict:
    path = Path(brand_path)
    if not path.exists():
        console.print(f"[red]Brand profile not found: {path}[/red]")
        console.print(f"[dim]Copy brands/example_client.json and edit it for your client.[/dim]")
        sys.exit(1)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        console.print(f"[red]Invalid JSON in brand profile: {e}[/red]")
        sys.exit(1)


@click.command()
@click.option("--brand", required=True, help="Path to brand profile JSON (see brands/example_client.json)")
@click.option("--weeks", default=2, show_default=True, help="Number of weeks of content to generate")
@click.option(
    "--platforms",
    default=None,
    multiple=True,
    help="Platforms to generate for (overrides brand profile). E.g. --platforms instagram linkedin",
)
@click.option("--start-date", default=None, help="Start date YYYY-MM-DD (defaults to next Monday)")
@click.option("--push-buffer", is_flag=True, help="Push scheduled posts to Buffer (requires BUFFER_ACCESS_TOKEN)")
@click.option("--dry-run", is_flag=True, help="Preview schedule + cost estimate without generating content")
@click.option("--verbose", "-v", is_flag=True, help="Debug logging")
def main(brand, weeks, platforms, start_date, push_buffer, dry_run, verbose):
    """Generate a multi-week social media content calendar powered by AI."""
    setup_logging(verbose)
    Config.validate()

    brand_data = load_brand(brand)

    # Platform override
    if platforms:
        brand_data["posting_frequency"] = {
            p: brand_data.get("posting_frequency", {}).get(p, 3)
            for p in platforms
        }

    # Determine start date (default: next Monday)
    if start_date:
        try:
            sdate = date.fromisoformat(start_date)
        except ValueError:
            console.print("[red]Invalid date format. Use YYYY-MM-DD.[/red]")
            sys.exit(1)
    else:
        today = date.today()
        days_until_monday = (7 - today.weekday()) % 7 or 7
        sdate = today + timedelta(days=days_until_monday)

    # Build schedule
    schedule = plan_content_calendar(brand_data, weeks)
    total_posts = len(schedule)

    # ── Header ────────────────────────────────────────────────────────────
    console.print(Panel.fit(
        f"[bold cyan]AI Social Media Content Engine[/bold cyan]\n"
        f"[dim]Client:[/dim] [bold]{brand_data['name']}[/bold]   "
        f"[dim]Weeks:[/dim] {weeks}   "
        f"[dim]Posts:[/dim] {total_posts}   "
        f"[dim]Starts:[/dim] {sdate}",
        border_style="cyan",
    ))

    if dry_run:
        _print_schedule_preview(schedule, sdate)
        # Rough estimate: ~400 tokens in + 300 out per post
        est_cost = Config.estimate_cost(400 * total_posts, 300 * total_posts)
        console.print(f"\n[yellow]Dry run — no content generated.[/yellow]")
        console.print(f"Estimated API cost for full run: [bold]${est_cost:.4f}[/bold]")
        return

    # ── Generate ──────────────────────────────────────────────────────────
    posts: list[GeneratedPost] = []
    failed = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Generating posts...", total=total_posts)

        for item in schedule:
            platform_name = item["platform"]
            try:
                platform_spec = get_platform(platform_name)
                post = generate_post(
                    brand=brand_data,
                    platform=platform_spec,
                    post_type=item["post_type"],
                    week=item["week"],
                    day=item["day"],
                )
                posts.append(post)
                progress.update(
                    task,
                    advance=1,
                    description=f"[dim]{platform_spec.display_name} {item['post_type']}[/dim]",
                )
            except ValueError as e:
                console.print(f"[yellow]Skipping unknown platform '{platform_name}': {e}[/yellow]")
                progress.advance(task)
                failed += 1
            except RuntimeError as e:
                console.print(f"\n[red]Fatal error: {e}[/red]")
                sys.exit(1)
            except Exception as e:
                console.print(f"\n[red]Failed to generate post (week {item['week']} day {item['day']} {platform_name}): {e}[/red]")
                failed += 1
                progress.advance(task)

    if not posts:
        console.print("[red]No posts were generated. Check your configuration.[/red]")
        sys.exit(1)

    # ── Export ────────────────────────────────────────────────────────────
    run_label = f"{brand_data['name'].lower().replace(' ', '_')}_{sdate}"
    output_dir = Config.OUTPUT_DIR / run_label
    output_dir.mkdir(parents=True, exist_ok=True)

    df = posts_to_dataframe(posts, sdate)
    csv_path = export_csv(df, output_dir / "content_calendar.csv")
    buffer_csv_path = export_buffer_csv(df, output_dir / "buffer_import.csv")
    json_path = export_json(posts, output_dir / "posts.json")

    # ── Buffer push ───────────────────────────────────────────────────────
    buffer_result = None
    if push_buffer:
        console.print("\n[cyan]Pushing to Buffer...[/cyan]")
        try:
            buffer_result = push_to_buffer(posts, sdate)
        except RuntimeError as e:
            console.print(f"[red]Buffer push failed: {e}[/red]")

    # ── Summary ───────────────────────────────────────────────────────────
    _print_summary(posts, failed, csv_path, buffer_csv_path, json_path, buffer_result)


def _print_schedule_preview(schedule: list[dict], start_date: date) -> None:
    from datetime import timedelta
    table = Table(title="Content Schedule Preview", show_lines=False)
    table.add_column("Date", style="dim")
    table.add_column("Platform", style="cyan")
    table.add_column("Post Type", style="green")

    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for item in schedule:
        delta = (item["week"] - 1) * 7 + (item["day"] - 1)
        d = start_date + timedelta(days=delta)
        table.add_row(
            f"{d.strftime('%a %d %b')} (W{item['week']})",
            item["platform"].title(),
            item["post_type"].replace("_", " ").title(),
        )
    console.print(table)


def _print_summary(
    posts: list[GeneratedPost],
    failed: int,
    csv_path,
    buffer_csv_path,
    json_path,
    buffer_result,
) -> None:
    total_cost = llm.usage.total_cost_usd

    table = Table(title=f"Generation Complete — {len(posts)} posts", show_lines=False)
    table.add_column("Platform", style="cyan")
    table.add_column("Posts", justify="right")

    from collections import Counter
    counts = Counter(p.platform for p in posts)
    for platform, count in sorted(counts.items()):
        table.add_row(platform.title(), str(count))

    console.print(table)

    console.print(f"\n[bold green]✓[/bold green] Generated {len(posts)} posts, {failed} failed")
    console.print(f"[bold green]✓[/bold green] API cost: [bold]${total_cost:.4f}[/bold]  ({llm.usage.summary()})")
    console.print(f"\n[bold]Output files:[/bold]")
    console.print(f"  📄 Full CSV:      {csv_path}")
    console.print(f"  📤 Buffer import: {buffer_csv_path}")
    console.print(f"  📦 JSON:          {json_path}")

    if buffer_result:
        status = "green" if buffer_result["failed"] == 0 else "yellow"
        console.print(
            f"\n[{status}]Buffer:[/{status}] "
            f"{buffer_result['scheduled']} scheduled, {buffer_result['failed']} failed"
        )
        for err in buffer_result.get("errors", []):
            console.print(f"  [red]• {err}[/red]")


if __name__ == "__main__":
    main()
