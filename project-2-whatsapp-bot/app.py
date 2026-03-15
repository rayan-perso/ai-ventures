"""
WhatsApp Business Bot — FastAPI application entry point.

Exposes:
  GET  /webhook       — Meta webhook verification
  POST /webhook       — Incoming WhatsApp messages
  GET  /leads         — View captured leads (basic auth via token)
  GET  /health        — Health check
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, Depends, Query
from fastapi.responses import PlainTextResponse, JSONResponse

from config import get_settings, Settings
from storage import ConversationState, create_storage, BaseStorage
from handlers.whatsapp import WhatsAppClient, parse_webhook_message
from handlers.ai_handler import generate_response

logger = logging.getLogger(__name__)

# ── App lifespan (startup / shutdown) ─────────────────────────────────────────
_storage: BaseStorage | None = None
_wa_client: WhatsAppClient | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _storage, _wa_client
    settings = get_settings()

    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    settings.validate_llm()
    _storage = create_storage(settings)
    _wa_client = WhatsAppClient(
        phone_number_id=settings.whatsapp_phone_number_id,
        access_token=settings.whatsapp_access_token,
    )

    logger.info(f"WhatsApp bot started — LLM: {settings.llm_provider}, Storage: {settings.storage_backend}")
    yield

    if _wa_client:
        await _wa_client.close()
    logger.info("Bot shut down.")


app = FastAPI(title="WhatsApp Business Bot", lifespan=lifespan)


# ── Dependencies ───────────────────────────────────────────────────────────────
def get_storage() -> BaseStorage:
    if _storage is None:
        raise RuntimeError("Storage not initialised")
    return _storage


def get_wa_client() -> WhatsAppClient:
    if _wa_client is None:
        raise RuntimeError("WhatsApp client not initialised")
    return _wa_client


# ── Webhook verification (GET) ────────────────────────────────────────────────
@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Meta calls this to verify the webhook URL is owned by you."""
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_webhook_verify_token:
        logger.info("Webhook verified successfully")
        return PlainTextResponse(hub_challenge)
    logger.warning(f"Webhook verification failed — token mismatch")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


# ── Incoming messages (POST) ──────────────────────────────────────────────────
@app.post("/webhook")
async def receive_message(
    request: Request,
    storage: BaseStorage = Depends(get_storage),
    wa: WhatsAppClient = Depends(get_wa_client),
):
    """Handle incoming WhatsApp messages from Meta."""
    try:
        payload = await request.json()
    except Exception:
        # Meta sometimes sends empty pings — return 200 to avoid retry storm
        return JSONResponse({"status": "ok"})

    parsed = parse_webhook_message(payload)
    if not parsed:
        # Status update or unhandled type — acknowledge and move on
        return JSONResponse({"status": "ok"})

    phone = parsed["from_number"]
    user_text = parsed.get("text") or ""
    message_id = parsed["message_id"]
    settings = get_settings()

    # Mark as read immediately (better UX — user sees the tick)
    await wa.mark_as_read(message_id)

    # Load or create conversation state
    state = storage.get_conversation(phone)
    if state is None:
        state = ConversationState(phone_number=phone)
        logger.info(f"New conversation: {phone} ({parsed.get('display_name', 'unknown')})")

    # Record user message
    state.add_message("user", user_text)

    # Generate AI response
    try:
        response_text, lead = await generate_response(
            user_message=user_text,
            state=state,
            settings=settings,
        )
    except Exception as e:
        logger.error(f"AI response failed for {phone}: {e}", exc_info=True)
        response_text = (
            "Sorry, I'm having a technical issue right now. "
            f"Please call us directly on {settings.business_phone or 'our main line'}."
        )
        lead = None

    # Record bot response and save state
    state.add_message("assistant", response_text)
    storage.save_conversation(state)

    # Save lead and notify if captured
    if lead:
        storage.save_lead(lead)
        if settings.lead_notify_number:
            await _notify_lead(wa, settings, lead)

    # Send reply to WhatsApp
    try:
        await wa.send_text(to=phone, text=response_text)
    except Exception as e:
        logger.error(f"Failed to send WhatsApp reply to {phone}: {e}")

    return JSONResponse({"status": "ok"})


async def _notify_lead(wa: WhatsAppClient, settings: Settings, lead) -> None:
    """Send a WhatsApp notification to the business owner when a lead is captured."""
    msg = (
        f"🔔 New Lead Captured\n\n"
        f"📱 Phone: {lead.phone_number}\n"
        f"👤 Name: {lead.name or 'Not provided'}\n"
        f"💬 Interest: {lead.service_interest or 'Not specified'}\n"
        f"🕐 Preferred time: {lead.preferred_time or 'Not specified'}"
    )
    try:
        await wa.send_text(to=settings.lead_notify_number, text=msg)
    except Exception as e:
        logger.warning(f"Lead notification failed: {e}")


# ── Leads dashboard ────────────────────────────────────────────────────────────
@app.get("/leads")
async def list_leads(
    token: str = Query(..., description="Admin token (set LEADS_TOKEN in .env)"),
    storage: BaseStorage = Depends(get_storage),
):
    """
    Basic leads export. In production, protect this behind proper auth.
    Access: GET /leads?token=your_secret_token
    """
    expected = os.getenv("LEADS_TOKEN", "")
    if not expected or token != expected:
        raise HTTPException(status_code=401, detail="Invalid token")

    leads = storage.get_all_leads()
    return {
        "count": len(leads),
        "leads": [l.to_dict() for l in leads],
    }


# ── Health check ───────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    settings = get_settings()
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "storage": settings.storage_backend,
        "business": settings.business_name,
    }
