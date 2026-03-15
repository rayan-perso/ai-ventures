"""
Exports generated content to CSV (Buffer/Hootsuite compatible) and JSON.
Optionally pushes to Buffer API if credentials are configured.
"""
import json
import logging
import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from content_engine import GeneratedPost
from config import Config

logger = logging.getLogger(__name__)

# Buffer's CSV import format (as of 2025)
BUFFER_CSV_COLUMNS = [
    "Date",
    "Time",
    "Platform",
    "Content",
    "Link",
    "Image URL",
]


def posts_to_dataframe(posts: list[GeneratedPost], start_date: date) -> pd.DataFrame:
    """Convert posts to a pandas DataFrame with scheduled dates."""
    rows = []
    for post in posts:
        # week 1 day 1 = start_date Monday, etc.
        delta = (post.week - 1) * 7 + (post.day - 1)
        post_date = start_date + timedelta(days=delta)

        rows.append({
            "Date": post_date.strftime("%Y-%m-%d"),
            "Time": _default_time(post.platform),
            "Platform": post.platform.title(),
            "Post Type": post.post_type.replace("_", " ").title(),
            "Content": post.content,
            "Characters": post.char_count,
            "Words": post.word_count,
            "Week": post.week,
            "Cost USD": f"${post.cost_usd:.4f}",
            "Link": "",
            "Image URL": "",
        })

    return pd.DataFrame(rows)


def _default_time(platform: str) -> str:
    """Optimal posting times per platform (based on general research)."""
    times = {
        "instagram": "09:00",
        "linkedin": "08:30",
        "facebook": "13:00",
        "twitter": "10:00",
        "tiktok_caption": "19:00",
    }
    return times.get(platform, "10:00")


def export_csv(df: pd.DataFrame, output_path: Path) -> Path:
    """Export full CSV (all columns) for review."""
    df.to_csv(output_path, index=False)
    logger.info(f"Saved full CSV: {output_path}")
    return output_path


def export_buffer_csv(df: pd.DataFrame, output_path: Path) -> Path:
    """Export Buffer-compatible CSV (their import format)."""
    buf_df = df[["Date", "Time", "Platform", "Content", "Link", "Image URL"]].copy()
    buf_df.to_csv(output_path, index=False)
    logger.info(f"Saved Buffer CSV: {output_path}")
    return output_path


def export_json(posts: list[GeneratedPost], output_path: Path) -> Path:
    """Export structured JSON for programmatic use."""
    data = [p.model_dump() for p in posts]
    output_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    logger.info(f"Saved JSON: {output_path}")
    return output_path


def push_to_buffer(posts: list[GeneratedPost], start_date: date) -> dict:
    """
    Push posts directly to Buffer via API.
    Requires BUFFER_ACCESS_TOKEN in .env.
    Returns summary dict with success/failure counts.
    """
    import httpx

    token = os.getenv("BUFFER_ACCESS_TOKEN")
    if not token:
        raise RuntimeError(
            "BUFFER_ACCESS_TOKEN not set. Get it from https://buffer.com/developers/apps"
        )

    # First, fetch connected profiles
    resp = httpx.get(
        "https://api.bufferapp.com/1/profiles.json",
        params={"access_token": token},
        timeout=15,
    )
    resp.raise_for_status()
    profiles = {p["service"]: p["id"] for p in resp.json()}

    results = {"scheduled": 0, "failed": 0, "errors": []}

    for post in posts:
        platform_key = post.platform.replace("tiktok_caption", "tiktok")
        profile_id = profiles.get(platform_key)
        if not profile_id:
            results["errors"].append(f"No Buffer profile found for {post.platform}")
            results["failed"] += 1
            continue

        delta = (post.week - 1) * 7 + (post.day - 1)
        post_date = start_date + timedelta(days=delta)
        scheduled_at = f"{post_date.isoformat()}T{_default_time(post.platform)}:00+04:00"

        try:
            update_resp = httpx.post(
                "https://api.bufferapp.com/1/updates/create.json",
                data={
                    "access_token": token,
                    "profile_ids[]": profile_id,
                    "text": post.content,
                    "scheduled_at": scheduled_at,
                },
                timeout=15,
            )
            update_resp.raise_for_status()
            results["scheduled"] += 1
            logger.info(f"Buffered {post.platform} post for {post_date}")
        except httpx.HTTPStatusError as e:
            err = f"{post.platform} post on {post_date}: {e.response.text}"
            results["errors"].append(err)
            results["failed"] += 1
            logger.error(f"Buffer push failed: {err}")

    return results
