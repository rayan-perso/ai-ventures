"""
Core content generation engine.
Handles system prompt assembly, content batching, and post validation.
"""
import logging
import random
from typing import Any

from pydantic import BaseModel

from platforms import PlatformSpec, get_post_type_instruction, POST_TYPES
import llm

logger = logging.getLogger(__name__)


class GeneratedPost(BaseModel):
    platform: str
    post_type: str
    week: int
    day: int
    content: str
    hashtags: list[str] = []
    char_count: int = 0
    word_count: int = 0
    cost_usd: float = 0.0

    def model_post_init(self, __context: Any) -> None:
        self.char_count = len(self.content)
        self.word_count = len(self.content.split())


def _build_system_prompt(brand: dict, platform: PlatformSpec) -> str:
    pillars = "\n".join(f"  - {p}" for p in brand.get("content_pillars", []))
    products = "\n".join(f"  - {p}" for p in brand.get("products_services", []))
    avoid = ", ".join(brand.get("avoid", []))
    ctas = "\n".join(f"  - {c}" for c in brand.get("cta_options", []))

    return f"""You are a professional social media copywriter creating content for {brand['name']}.

BRAND PROFILE:
- Business: {brand['name']} ({brand['industry']})
- Location: {brand.get('location', 'UAE')}
- Tagline: {brand.get('tagline', '')}
- Unique selling point: {brand.get('usp', '')}
- Target audience: {brand['target_audience']}
- Brand tone: {brand['tone']}
- Language: {brand.get('language', 'en')}

PRODUCTS / SERVICES:
{products}

CONTENT PILLARS (rotate through these):
{pillars}

CALL-TO-ACTION OPTIONS (use one per post naturally):
{ctas}

WHAT TO AVOID:
{avoid}

PLATFORM: {platform.display_name}
{platform.tone_modifier}

RULES:
- Never make up fake reviews, statistics, or claims the brand hasn't made
- Keep content authentic to the brand voice — no generic AI-sounding text
- Every post must provide real value OR a clear reason to engage
- Character limit for this platform: {platform.char_limit} characters
- Output ONLY the post content — no explanations, no "Here is your post:" preamble
"""


def _build_user_prompt(post_type: str, week: int, day_of_week: str, extra_context: str = "") -> str:
    instruction = get_post_type_instruction(post_type)
    context_line = f"\nExtra context: {extra_context}" if extra_context else ""
    return (
        f"Write a {post_type} post for {day_of_week} of week {week}.\n"
        f"Post brief: {instruction}{context_line}\n\n"
        "Output only the post text. Do not include any labels or explanations."
    )


def generate_post(
    brand: dict,
    platform: PlatformSpec,
    post_type: str,
    week: int,
    day: int,
) -> GeneratedPost:
    """Generate a single post. Returns a validated GeneratedPost."""
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_name = days[(day - 1) % 7]

    system = _build_system_prompt(brand, platform)
    user = _build_user_prompt(post_type, week, day_name)

    logger.info(f"Generating {platform.display_name} {post_type} (week {week}, {day_name})")

    response = llm.chat(system=system, user=user, temperature=0.82, max_tokens=600)

    content = response.content

    # Trim to platform char limit with a warning (don't silently truncate)
    if len(content) > platform.char_limit:
        logger.warning(
            f"Post exceeded {platform.display_name} limit "
            f"({len(content)} > {platform.char_limit} chars). Trimming."
        )
        content = content[: platform.char_limit - 3] + "..."

    return GeneratedPost(
        platform=platform.name,
        post_type=post_type,
        week=week,
        day=day,
        content=content,
        cost_usd=response.cost_usd,
    )


def plan_content_calendar(brand: dict, weeks: int) -> list[dict]:
    """
    Build a posting schedule based on brand's per-platform frequency.
    Returns list of {week, day, platform, post_type} dicts.
    """
    frequency = brand.get("posting_frequency", {})
    schedule = []

    for platform_name, posts_per_week in frequency.items():
        if posts_per_week <= 0:
            continue
        # Distribute posts evenly across Mon-Sun
        day_slots = _distribute_days(posts_per_week)
        for week in range(1, weeks + 1):
            # Rotate through post types, ensuring variety
            type_pool = _build_type_pool(posts_per_week)
            for i, day in enumerate(day_slots):
                schedule.append({
                    "week": week,
                    "day": day,
                    "platform": platform_name,
                    "post_type": type_pool[i % len(type_pool)],
                })

    # Sort by week then day for clean output
    schedule.sort(key=lambda x: (x["week"], x["day"]))
    return schedule


def _distribute_days(posts_per_week: int) -> list[int]:
    """Spread N posts across Mon-Sun as evenly as possible."""
    all_days = list(range(1, 8))  # 1=Mon ... 7=Sun
    if posts_per_week >= 7:
        return all_days[:posts_per_week]
    # Space them out
    step = 7 / posts_per_week
    return sorted(set(round(1 + i * step) for i in range(posts_per_week)))


def _build_type_pool(posts_per_week: int) -> list[str]:
    """Return a shuffled pool of post types with good variety."""
    # Prioritise tip, showcase, social_proof — most engaging types
    priority = ["tip", "showcase", "social_proof", "story", "promo", "question", "quote"]
    # Repeat priority list to fill the pool
    pool = (priority * ((posts_per_week // len(priority)) + 2))[:posts_per_week]
    random.shuffle(pool)
    return pool
