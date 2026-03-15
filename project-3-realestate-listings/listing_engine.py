"""
Core listing generation engine.
Takes raw property data + platform target → produces polished listing copy.
Handles English, Arabic, and bilingual output.
"""
import logging
from dataclasses import dataclass
from typing import Optional

from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from dubai_knowledge import get_neighbourhood, get_platform_config

logger = logging.getLogger(__name__)


# ── Data Models ────────────────────────────────────────────────────────────────

class PropertyInput(BaseModel):
    # Core details — required
    property_type: str          # apartment | villa | townhouse | penthouse | studio | office
    bedrooms: int | str         # 0 = studio, 1, 2, 3, 4, 5, "6+"
    bathrooms: int | str
    size_sqft: int
    price_aed: int
    location: str               # e.g. "Dubai Marina", "Business Bay"
    building_name: Optional[str] = None
    floor: Optional[str] = None           # e.g. "15th", "High floor", "Ground"
    unit_number: Optional[str] = None     # can omit for privacy

    # Property features
    furnished: str = "unfurnished"         # furnished | unfurnished | part_furnished
    view: Optional[str] = None             # e.g. "Sea view", "Marina view", "City view", "Pool view"
    parking: int = 1
    balcony: bool = True
    maid_room: bool = False
    storage: bool = False

    # Building/community amenities
    amenities: list[str] = []             # ["Pool", "Gym", "Concierge", "Sauna", "Kids play area"]

    # Listing context
    listing_type: str = "sale"            # sale | rent
    annual_rent_aed: Optional[int] = None  # for rent listings
    cheques: Optional[int] = None          # number of post-dated cheques accepted for rent
    available_from: Optional[str] = None   # e.g. "Immediately", "1 May 2026"
    rera_number: Optional[str] = None      # regulatory compliance

    # Contact (for platforms that include it)
    agent_name: Optional[str] = None
    agent_phone: Optional[str] = None
    agency_name: Optional[str] = None

    # Language
    language: str = "en"                   # en | ar | both


@dataclass
class GeneratedListing:
    platform: str
    language: str
    title: str
    description: str
    hashtags: list[str]
    char_count: int
    word_count: int
    cost_usd: float = 0.0

    def full_text(self) -> str:
        if self.title:
            return f"{self.title}\n\n{self.description}"
        return self.description


# ── Prompt engineering ─────────────────────────────────────────────────────────

def _format_price(price_aed: int, listing_type: str, annual_rent: Optional[int] = None, cheques: Optional[int] = None) -> str:
    if listing_type == "rent" and annual_rent:
        monthly = annual_rent // 12
        cheque_str = f" ({cheques} cheques)" if cheques else ""
        return f"AED {annual_rent:,}/year (AED {monthly:,}/month){cheque_str}"
    return f"AED {price_aed:,}"


def _build_system_prompt_en(prop: PropertyInput, platform_config: dict, neighbourhood: dict) -> str:
    price_str = _format_price(prop.price_aed, prop.listing_type, prop.annual_rent_aed, prop.cheques)
    bedrooms_str = "Studio" if prop.bedrooms == 0 else f"{prop.bedrooms} Bedroom{'s' if prop.bedrooms > 1 else ''}"
    amenities_str = ", ".join(prop.amenities) if prop.amenities else "Standard building amenities"
    highlights = "\n".join(f"  - {h}" for h in neighbourhood["highlights"])

    agent_info = ""
    if prop.agent_name:
        agent_info = f"\nAgent: {prop.agent_name}"
        if prop.agency_name:
            agent_info += f" | {prop.agency_name}"
        if prop.agent_phone:
            agent_info += f" | {prop.agent_phone}"

    return f"""You are a senior real estate copywriter specialising in Dubai property.
Your listings are known for being authentic, specific, and compelling — never generic.

PROPERTY DETAILS:
- Type: {bedrooms_str} {prop.property_type.title()}
- Size: {prop.size_sqft:,} sqft
- Price: {price_str}
- Location: {prop.location}{f', {prop.building_name}' if prop.building_name else ''}
- Floor: {prop.floor or 'Not specified'}
- View: {prop.view or 'Not specified'}
- Furnished: {prop.furnished.replace('_', ' ').title()}
- Parking: {prop.parking} space{'s' if prop.parking > 1 else ''}
- Balcony: {'Yes' if prop.balcony else 'No'}
- Maid's Room: {'Yes' if prop.maid_room else 'No'}
- Storage: {'Yes' if prop.storage else 'No'}
- Amenities: {amenities_str}
- Available: {prop.available_from or 'Upon completion of sale'}
- RERA Number: {prop.rera_number or 'N/A'}{agent_info}

NEIGHBOURHOOD CONTEXT — {neighbourhood['display_name']}:
Lifestyle: {neighbourhood['lifestyle']}
Typical buyer: {neighbourhood['buyer_profile']}
Key highlights:
{highlights}

PLATFORM: {platform_config['name']}
Tone: {platform_config['tone']}
Writing instructions: {platform_config['instructions']}

RULES:
- Be specific, not vague. "Panoramic Marina views from the 28th floor" beats "great views".
- Never use banned clichés: "stunning", "luxurious", "amazing", "don't miss out", "rare opportunity", "dream home"
- Real estate compliance: only state facts provided — do not invent features
- Every listing must answer: What is it? Where is it? Why does it stand out? What's the lifestyle? What's the investment case?
- Output format: JSON with keys "title" and "description". Title may be empty string if platform doesn't use one.
- No preamble or explanation — output ONLY the JSON.
"""


def _build_system_prompt_ar(prop: PropertyInput, platform_config: dict, neighbourhood: dict) -> str:
    price_str = _format_price(prop.price_aed, prop.listing_type, prop.annual_rent_aed, prop.cheques)
    bedrooms_str = "استوديو" if prop.bedrooms == 0 else f"{prop.bedrooms} غرف نوم"

    return f"""أنت محرر عقاري محترف متخصص في سوق العقارات الدبوي.
أسلوبك: دقيق، احترافي، ومقنع — مع لغة عربية سليمة وطبيعية.

تفاصيل العقار:
- النوع: {bedrooms_str} {prop.property_type}
- المساحة: {prop.size_sqft:,} قدم مربع
- السعر: {price_str}
- الموقع: {prop.location}{f'، {prop.building_name}' if prop.building_name else ''}
- الإطلالة: {prop.view or 'غير محدد'}
- مفروش: {'مفروش' if prop.furnished == 'furnished' else 'غير مفروش'}
- مواقف سيارات: {prop.parking}
- المرافق: {', '.join(prop.amenities) if prop.amenities else 'مرافق المبنى القياسية'}

المنطقة: {neighbourhood['display_name']}
{neighbourhood['lifestyle']}

المنصة: {platform_config['name']}

التعليمات:
- اكتب إعلاناً احترافياً باللغة العربية الفصحى مع طابع إماراتي/خليجي مناسب
- الوصف يجب أن يجيب على: ما هو؟ أين هو؟ لماذا هو مميز؟ ما هي نمط الحياة؟
- لا تستخدم عبارات مبتذلة مثل "فرصة لا تعوض" أو "عرض حصري"
- النتيجة يجب أن تكون JSON بمفتاحين فقط: "title" و "description"
- لا تضيف أي شرح أو مقدمة — فقط JSON
"""


def _build_user_prompt(listing_type: str, platform: str) -> str:
    action = "for sale" if listing_type == "sale" else "for rent"
    return (
        f"Generate a property listing ({action}) for {platform}. "
        "Output ONLY valid JSON with keys 'title' and 'description'. No other text."
    )


# ── LLM call ──────────────────────────────────────────────────────────────────

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=20),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def _call_llm(provider: str, client, model: str, system: str, user: str) -> tuple[str, int, int]:
    """Returns (raw_text, input_tokens, output_tokens)."""
    if provider == "openai":
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.75,
            max_tokens=1000,
            response_format={"type": "json_object"},
        )
        return (
            resp.choices[0].message.content.strip(),
            resp.usage.prompt_tokens,
            resp.usage.completion_tokens,
        )
    elif provider == "anthropic":
        resp = client.messages.create(
            model=model,
            system=system,
            messages=[{"role": "user", "content": user}],
            max_tokens=1000,
            temperature=0.75,
        )
        return (
            resp.content[0].text.strip(),
            resp.usage.input_tokens,
            resp.usage.output_tokens,
        )
    raise RuntimeError(f"Unknown provider: {provider}")


def _parse_llm_json(raw: str) -> tuple[str, str]:
    """Parse title+description from LLM JSON response."""
    import json, re
    # Strip any markdown code fences
    raw = re.sub(r"```json\s*|```\s*", "", raw).strip()
    try:
        data = json.loads(raw)
        return data.get("title", ""), data.get("description", raw)
    except json.JSONDecodeError:
        logger.warning("LLM did not return valid JSON — using raw output as description")
        return "", raw


def _get_instagram_hashtags(prop: PropertyInput, neighbourhood: dict) -> list[str]:
    base = [
        "#DubaiRealEstate",
        "#Dubai",
        f"#{neighbourhood['display_name'].replace(' ', '')}",
        "#DubaiProperty",
        "#UAEProperty",
        "#PropertyDubai",
        f"#{prop.property_type.title()}ForSale" if prop.listing_type == "sale" else f"#{prop.property_type.title()}ForRent",
        "#DubaiInvestment",
        "#DubaiLiving",
        "#RealEstateDubai",
        "#DubaiHomes",
        "#PropertyInvestment",
    ]
    if prop.view and "sea" in prop.view.lower():
        base.append("#SeaViewDubai")
    if prop.view and "marina" in prop.view.lower():
        base.append("#MarinaView")
    return base[:15]


# ── Main generation function ──────────────────────────────────────────────────

def generate_listing(
    prop: PropertyInput,
    platform: str,
    settings,  # Settings object from config
) -> GeneratedListing:
    """Generate a listing for one platform."""
    platform_config = get_platform_config(platform)
    neighbourhood = get_neighbourhood(prop.location)

    # Set up LLM client
    if settings.active_provider() == "openai":
        from openai import OpenAI
        provider = "openai"
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        model = settings.OPENAI_MODEL
    elif settings.active_provider() == "anthropic":
        import anthropic
        provider = "anthropic"
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        model = settings.ANTHROPIC_MODEL
    else:
        raise RuntimeError("No LLM provider configured")

    results = {}

    languages = ["en"] if prop.language == "en" else (["ar"] if prop.language == "ar" else ["en", "ar"])

    for lang in languages:
        if lang == "en":
            system = _build_system_prompt_en(prop, platform_config, neighbourhood)
        else:
            system = _build_system_prompt_ar(prop, platform_config, neighbourhood)

        user = _build_user_prompt(prop.listing_type, platform_config["name"])
        logger.info(f"Generating {platform_config['name']} listing in {lang.upper()}")

        raw, in_tok, out_tok = _call_llm(provider, client, model, system, user)
        cost = settings.estimate_cost(in_tok, out_tok)

        title, description = _parse_llm_json(raw)

        # Trim to platform limits
        if platform_config["title_max"] and len(title) > platform_config["title_max"]:
            logger.warning(f"Title trimmed to {platform_config['title_max']} chars")
            title = title[: platform_config["title_max"] - 3] + "..."
        if len(description) > platform_config["description_max"]:
            logger.warning(f"Description trimmed to {platform_config['description_max']} chars")
            description = description[: platform_config["description_max"] - 3] + "..."

        hashtags = _get_instagram_hashtags(prop, neighbourhood) if platform == "instagram_caption" else []

        results[lang] = GeneratedListing(
            platform=platform,
            language=lang,
            title=title,
            description=description,
            hashtags=hashtags,
            char_count=len(title) + len(description),
            word_count=len((title + " " + description).split()),
            cost_usd=cost,
        )

    # If bilingual, return combined result
    if prop.language == "both" and "en" in results and "ar" in results:
        en = results["en"]
        ar = results["ar"]
        combined_desc = f"{en.description}\n\n{'─' * 40}\n\n{ar.description}"
        return GeneratedListing(
            platform=platform,
            language="both",
            title=en.title,
            description=combined_desc,
            hashtags=en.hashtags,
            char_count=len(combined_desc),
            word_count=len(combined_desc.split()),
            cost_usd=en.cost_usd + ar.cost_usd,
        )

    return results[languages[0]]
