"""
WhatsApp Cloud API integration.
Handles sending messages, parsing incoming webhooks, and media handling.
"""
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

WHATSAPP_API_VERSION = "v19.0"
WHATSAPP_BASE_URL = f"https://graph.facebook.com/{WHATSAPP_API_VERSION}"


class WhatsAppClient:
    def __init__(self, phone_number_id: str, access_token: str):
        self.phone_number_id = phone_number_id
        self.access_token = access_token
        self._client = httpx.AsyncClient(
            base_url=WHATSAPP_BASE_URL,
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
            },
            timeout=15.0,
        )

    async def send_text(self, to: str, text: str) -> dict:
        """Send a plain text message."""
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }
        return await self._post(f"/{self.phone_number_id}/messages", payload)

    async def send_template(
        self,
        to: str,
        template_name: str,
        language_code: str = "en_US",
        components: Optional[list] = None,
    ) -> dict:
        """Send a pre-approved WhatsApp template message."""
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language_code},
            },
        }
        if components:
            payload["template"]["components"] = components
        return await self._post(f"/{self.phone_number_id}/messages", payload)

    async def send_interactive_buttons(
        self,
        to: str,
        body_text: str,
        buttons: list[dict],  # [{"id": "btn_1", "title": "Book Now"}]
        header_text: Optional[str] = None,
    ) -> dict:
        """Send a message with up to 3 quick-reply buttons."""
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body_text},
                "action": {
                    "buttons": [
                        {"type": "reply", "reply": {"id": b["id"], "title": b["title"][:20]}}
                        for b in buttons[:3]
                    ]
                },
            },
        }
        if header_text:
            payload["interactive"]["header"] = {"type": "text", "text": header_text}
        return await self._post(f"/{self.phone_number_id}/messages", payload)

    async def mark_as_read(self, message_id: str) -> None:
        """Mark a message as read (shows double blue tick to sender)."""
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
        }
        try:
            await self._post(f"/{self.phone_number_id}/messages", payload)
        except Exception as e:
            logger.warning(f"Failed to mark message {message_id} as read: {e}")

    async def _post(self, path: str, payload: dict) -> dict:
        resp = await self._client.post(path, json=payload)
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            logger.error(f"WhatsApp API error {e.response.status_code}: {e.response.text}")
            raise
        return resp.json()

    async def close(self) -> None:
        await self._client.aclose()


def parse_webhook_message(payload: dict) -> Optional[dict]:
    """
    Extract the relevant message data from a WhatsApp webhook payload.
    Returns None if this isn't a user message (e.g., status update).
    """
    try:
        entry = payload["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]

        # Status updates (message delivered, read) — ignore
        if "statuses" in value and "messages" not in value:
            return None

        messages = value.get("messages")
        if not messages:
            return None

        msg = messages[0]
        contact = value.get("contacts", [{}])[0]

        msg_type = msg.get("type")

        parsed = {
            "message_id": msg["id"],
            "from_number": msg["from"],
            "display_name": contact.get("profile", {}).get("name", ""),
            "timestamp": msg.get("timestamp"),
            "type": msg_type,
            "text": None,
            "button_reply_id": None,
        }

        if msg_type == "text":
            parsed["text"] = msg["text"]["body"]
        elif msg_type == "interactive":
            interactive = msg.get("interactive", {})
            if interactive.get("type") == "button_reply":
                parsed["button_reply_id"] = interactive["button_reply"]["id"]
                parsed["text"] = interactive["button_reply"]["title"]
        elif msg_type in ("image", "audio", "video", "document"):
            parsed["text"] = f"[{msg_type} received — I can only process text for now]"
        else:
            parsed["text"] = f"[Unsupported message type: {msg_type}]"

        return parsed

    except (KeyError, IndexError) as e:
        logger.debug(f"Could not parse webhook payload: {e}")
        return None
