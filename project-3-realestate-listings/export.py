"""
Export listings to multiple formats:
- Text files (plain copy-paste)
- Excel workbook (one sheet per platform)
- JSON (structured data for integrations)
"""
import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from jinja2 import Environment, BaseLoader

from listing_engine import GeneratedListing

logger = logging.getLogger(__name__)

# Plain text template for each listing
LISTING_TEXT_TEMPLATE = """
{{ '=' * 60 }}
PLATFORM: {{ listing.platform.upper().replace('_', ' ') }}
LANGUAGE: {{ listing.language.upper() }}
GENERATED: {{ timestamp }}
{{ '=' * 60 }}

{% if listing.title %}TITLE:
{{ listing.title }}

{% endif %}DESCRIPTION:
{{ listing.description }}
{% if listing.hashtags %}

HASHTAGS:
{{ listing.hashtags | join(' ') }}
{% endif %}

STATS: {{ listing.char_count }} chars | {{ listing.word_count }} words | Cost: ${{ "%.4f"|format(listing.cost_usd) }}
"""

_jinja = Environment(loader=BaseLoader())


def export_text(listings: list[GeneratedListing], output_path: Path) -> Path:
    """Export all listings as a clean text file."""
    tmpl = _jinja.from_string(LISTING_TEXT_TEMPLATE)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    parts = [tmpl.render(listing=l, timestamp=ts) for l in listings]
    output_path.write_text("\n".join(parts), encoding="utf-8")
    logger.info(f"Text export: {output_path}")
    return output_path


def export_excel(listings: list[GeneratedListing], output_path: Path) -> Path:
    """Export listings to an Excel workbook — one sheet per platform."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)  # Remove default empty sheet

    # Group by platform
    by_platform: dict[str, list[GeneratedListing]] = {}
    for listing in listings:
        by_platform.setdefault(listing.platform, []).append(listing)

    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    wrap = Alignment(wrap_text=True, vertical="top")
    thin = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for platform, plat_listings in by_platform.items():
        sheet_name = platform.replace("_", " ").title()[:31]
        ws = wb.create_sheet(title=sheet_name)

        headers = ["Platform", "Language", "Title", "Description", "Hashtags", "Chars", "Words", "Cost USD"]
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for row_idx, listing in enumerate(plat_listings, 2):
            ws.cell(row=row_idx, column=1, value=listing.platform.replace("_", " ").title())
            ws.cell(row=row_idx, column=2, value=listing.language.upper())
            ws.cell(row=row_idx, column=3, value=listing.title).alignment = wrap
            ws.cell(row=row_idx, column=4, value=listing.description).alignment = wrap
            ws.cell(row=row_idx, column=5, value=" ".join(listing.hashtags))
            ws.cell(row=row_idx, column=6, value=listing.char_count)
            ws.cell(row=row_idx, column=7, value=listing.word_count)
            ws.cell(row=row_idx, column=8, value=round(listing.cost_usd, 5))

            for col_idx in range(1, len(headers) + 1):
                ws.cell(row=row_idx, column=col_idx).border = thin

        # Column widths
        widths = [20, 12, 40, 80, 50, 10, 10, 12]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        ws.row_dimensions[1].height = 20

    wb.save(output_path)
    logger.info(f"Excel export: {output_path}")
    return output_path


def export_json(listings: list[GeneratedListing], output_path: Path) -> Path:
    """Export as JSON for integrations."""
    data = []
    for l in listings:
        data.append({
            "platform": l.platform,
            "language": l.language,
            "title": l.title,
            "description": l.description,
            "hashtags": l.hashtags,
            "char_count": l.char_count,
            "word_count": l.word_count,
            "cost_usd": round(l.cost_usd, 5),
        })
    output_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info(f"JSON export: {output_path}")
    return output_path
