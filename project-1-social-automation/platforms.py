"""
Platform-specific rules, character limits, and prompt engineering per network.
Each platform has distinct expectations — this module enforces them.
"""
from dataclasses import dataclass
from typing import List


@dataclass
class PlatformSpec:
    name: str
    display_name: str
    char_limit: int
    hashtag_count: int       # recommended hashtags
    emoji_style: str         # none | subtle | expressive
    tone_modifier: str       # appended to system prompt
    caption_label: str       # "Caption", "Tweet", "Post", etc.


PLATFORMS: dict[str, PlatformSpec] = {
    "instagram": PlatformSpec(
        name="instagram",
        display_name="Instagram",
        char_limit=2200,
        hashtag_count=12,
        emoji_style="expressive",
        tone_modifier=(
            "Write for Instagram. Lead with a strong first line that stops the scroll. "
            "Use line breaks for readability. End with a clear call to action. "
            "Add 10-15 relevant hashtags at the end, separated by a blank line."
        ),
        caption_label="Caption",
    ),
    "linkedin": PlatformSpec(
        name="linkedin",
        display_name="LinkedIn",
        char_limit=3000,
        hashtag_count=5,
        emoji_style="subtle",
        tone_modifier=(
            "Write for LinkedIn. Professional but human — no corporate jargon. "
            "Start with a hook (bold claim, question, or insight). "
            "Use short paragraphs (1-2 sentences). End with a question to drive comments. "
            "Add 3-5 professional hashtags."
        ),
        caption_label="Post",
    ),
    "facebook": PlatformSpec(
        name="facebook",
        display_name="Facebook",
        char_limit=63206,
        hashtag_count=5,
        emoji_style="subtle",
        tone_modifier=(
            "Write for Facebook. Community and conversational tone. "
            "Can be slightly longer and more story-like. "
            "Ask a question or invite shares to boost reach. "
            "2-3 hashtags max — Facebook users don't like hashtag spam."
        ),
        caption_label="Post",
    ),
    "twitter": PlatformSpec(
        name="twitter",
        display_name="Twitter / X",
        char_limit=280,
        hashtag_count=2,
        emoji_style="subtle",
        tone_modifier=(
            "Write for Twitter/X. Maximum 280 characters. Be punchy, direct, and clever. "
            "Cut every unnecessary word. One clear idea per tweet. "
            "1-2 hashtags max, only if they add reach."
        ),
        caption_label="Tweet",
    ),
    "tiktok_caption": PlatformSpec(
        name="tiktok_caption",
        display_name="TikTok",
        char_limit=2200,
        hashtag_count=8,
        emoji_style="expressive",
        tone_modifier=(
            "Write a TikTok caption. Young, energetic, trend-aware tone. "
            "First sentence must be a hook that makes someone stop scrolling. "
            "Keep it short — TikTok viewers don't read long captions. "
            "Add 6-10 trending hashtags that mix niche and broad."
        ),
        caption_label="Caption",
    ),
}


POST_TYPES = [
    "tip",          # Quick tip or advice
    "story",        # Behind-the-scenes or narrative
    "promo",        # Promotion, offer, or sale
    "question",     # Engagement question to followers
    "quote",        # Inspirational or brand-aligned quote
    "showcase",     # Product/service spotlight
    "social_proof", # Customer review or testimonial angle
]


def get_platform(name: str) -> PlatformSpec:
    key = name.lower().strip()
    if key not in PLATFORMS:
        available = ", ".join(PLATFORMS.keys())
        raise ValueError(f"Unknown platform '{name}'. Available: {available}")
    return PLATFORMS[key]


def get_post_type_instruction(post_type: str) -> str:
    instructions = {
        "tip": "Write a genuinely useful tip or insight related to the brand's industry. Make it specific, not generic advice.",
        "story": "Tell a short behind-the-scenes story about the brand — the people, the process, or a real moment. Human and authentic.",
        "promo": "Promote a specific product, service, or offer. Create urgency without being pushy. Make the value clear immediately.",
        "question": "Ask a thought-provoking question that gets the audience commenting. Tie it to the brand naturally, not forcefully.",
        "quote": "Write a short, memorable quote that aligns with the brand's values. Can be from a founder, a satisfied customer, or a universal truth about the industry.",
        "showcase": "Spotlight one specific product or service. Describe it vividly — benefits, experience, what makes it special.",
        "social_proof": "Write a post that references customer success, real reviews, or results the brand has delivered. Build trust and credibility.",
    }
    return instructions.get(post_type, "Write an engaging post for the brand.")
