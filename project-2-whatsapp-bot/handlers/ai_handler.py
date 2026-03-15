"""
AI response generation for WhatsApp conversations.
Handles: FAQ answering, lead capture, escalation detection, out-of-hours.
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from storage import ConversationState, Lead
from config import Settings

logger = logging.getLogger(__name__)


def _load_bot_config(config_path: str = "data/bot_config.json") -> dict:
    path = Path(config_path)
    if not path.exists():
        # Fall back to example config
        path = Path("data/bot_config.example.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _get_llm_client(settings: Settings):
    if settings.llm_provider == "openai":
        from openai import OpenAI
        return ("openai", OpenAI(api_key=settings.openai_api_key))
    elif settings.llm_provider == "anthropic":
        import anthropic
        return ("anthropic", anthropic.Anthropic(api_key=settings.anthropic_api_key))
    raise RuntimeError("No LLM provider configured")


def _is_within_hours(bot_config: dict) -> bool:
    tz = ZoneInfo(bot_config.get("timezone", "Asia/Dubai"))
    now = datetime.now(tz)
    day = now.strftime("%A")
    hours = bot_config.get("operating_hours", {}).get(day)
    if not hours:
        return False
    try:
        open_str, close_str = hours.split("-")
        open_h, open_m = map(int, open_str.split(":"))
        close_h, close_m = map(int, close_str.split(":"))
        open_minutes = open_h * 60 + open_m
        close_minutes = close_h * 60 + close_m
        current_minutes = now.hour * 60 + now.minute
        return open_minutes <= current_minutes <= close_minutes
    except Exception:
        return True  # Default to open if parsing fails


def _check_escalation(message: str, bot_config: dict) -> bool:
    keywords = bot_config.get("escalation_keywords", [])
    lower = message.lower()
    return any(kw in lower for kw in keywords)


def _build_system_prompt(bot_config: dict, state: ConversationState) -> str:
    services = "\n".join(
        f"  - {s['name']}: {s['price']} ({s['duration']})"
        for s in bot_config.get("services", [])
    )
    faqs = "\n".join(
        f"  Q: {f['question']}\n  A: {f['answer']}"
        for f in bot_config.get("faqs", [])
    )
    booking_info = ""
    if bot_config.get("booking_method") == "link":
        booking_info = f"Booking URL: {bot_config.get('booking_url', '')}"
    elif bot_config.get("booking_method") == "phone":
        booking_info = f"Booking phone: {bot_config.get('booking_phone', '')}"

    lead_fields = ", ".join(bot_config.get("lead_capture_fields", ["name", "service_interest"]))

    return f"""You are {bot_config.get('bot_name', 'Layla')}, a WhatsApp assistant for {bot_config['business_name']}.
Location: {bot_config.get('location', 'Dubai, UAE')}
Your persona: {bot_config.get('bot_persona', 'friendly, helpful, professional')}

SERVICES:
{services}

FREQUENTLY ASKED QUESTIONS:
{faqs}

BOOKING:
{booking_info}

LEAD CAPTURE INSTRUCTIONS:
Your secondary goal is to collect lead information naturally — never robotically.
Once you've answered a question and built a little rapport, ask for: {lead_fields}.
Ask one thing at a time. Never ask all at once.
When you have their name and service interest, add this JSON block at the END of your message (invisible to user — it will be parsed):
<lead>{{"name": "...", "service_interest": "...", "preferred_time": "..."}}</lead>

RULES:
- Keep responses SHORT — this is WhatsApp, not email. Max 3-4 sentences per message.
- Never make up prices or services not listed above.
- If you don't know something, say you'll have someone follow up — don't guess.
- Use line breaks naturally but don't over-format. No markdown tables or headers.
- Be warm and human. Avoid corporate phrases like "I'd be happy to assist."
- If the customer wants to escalate or is upset, acknowledge their frustration immediately.
- Respond in the same language the user writes in (Arabic or English).

CURRENT CONVERSATION STAGE: {state.stage}
LEAD ALREADY CAPTURED: {state.lead_captured}
"""


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=20),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def _call_llm(provider: str, client, model: str, system: str, history: list[dict], temperature: float = 0.7) -> str:
    if provider == "openai":
        messages = [{"role": "system", "content": system}] + history
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=400,
        )
        return resp.choices[0].message.content.strip()

    elif provider == "anthropic":
        resp = client.messages.create(
            model=model,
            system=system,
            messages=history,
            max_tokens=400,
            temperature=temperature,
        )
        return resp.content[0].text.strip()

    raise RuntimeError(f"Unknown provider: {provider}")


def _extract_lead_data(raw_response: str) -> tuple[str, dict | None]:
    """
    Parse hidden <lead>...</lead> tag from AI response.
    Returns (cleaned_text, lead_dict or None).
    """
    import re
    match = re.search(r"<lead>(.*?)</lead>", raw_response, re.DOTALL)
    if not match:
        return raw_response.strip(), None
    clean = raw_response[:match.start()].strip() + raw_response[match.end():].strip()
    try:
        lead_data = json.loads(match.group(1))
        return clean.strip(), lead_data
    except json.JSONDecodeError:
        return raw_response.strip(), None


async def generate_response(
    user_message: str,
    state: ConversationState,
    settings: Settings,
    bot_config_path: str = "data/bot_config.json",
) -> tuple[str, Lead | None]:
    """
    Generate an AI response for an incoming WhatsApp message.
    Returns (response_text, lead_if_captured).
    """
    bot_config = _load_bot_config(bot_config_path)

    # 1. Out-of-hours check
    if not _is_within_hours(bot_config):
        ooh_msg = bot_config.get("out_of_hours_message", "We're currently closed. We'll reply when we open!")
        return ooh_msg, None

    # 2. Escalation check (before AI call — catch obviously upset messages)
    if _check_escalation(user_message, bot_config):
        state.stage = "escalated"
        esc_msg = bot_config.get(
            "escalation_message",
            "I'm sorry to hear that. Please hold — our team will contact you shortly."
        )
        return esc_msg, None

    # 3. AI response
    provider, client = _get_llm_client(settings)
    model = settings.openai_model if provider == "openai" else settings.anthropic_model

    system = _build_system_prompt(bot_config, state)

    # Add current user message to history for context building
    history = state.get_history()
    history.append({"role": "user", "content": user_message})

    raw_response = _call_llm(provider, client, model, system, history)

    # 4. Extract lead data if AI embedded it
    clean_response, lead_data = _extract_lead_data(raw_response)

    captured_lead = None
    if lead_data and not state.lead_captured:
        captured_lead = Lead(
            phone_number=state.phone_number,
            name=lead_data.get("name", ""),
            service_interest=lead_data.get("service_interest", ""),
            preferred_time=lead_data.get("preferred_time", ""),
        )
        state.lead_captured = True
        logger.info(f"Lead extracted for {state.phone_number}: {lead_data}")

    return clean_response, captured_lead
