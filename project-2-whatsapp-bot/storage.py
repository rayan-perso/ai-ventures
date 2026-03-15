"""
Conversation state and lead storage.
Supports Redis (production) and in-memory (dev/testing).
Conversations expire after 24 hours of inactivity.
"""
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from typing import Optional

logger = logging.getLogger(__name__)

CONVERSATION_TTL = 86400  # 24 hours in seconds


@dataclass
class ConversationState:
    phone_number: str
    messages: list[dict] = field(default_factory=list)  # {role, content, ts}
    lead_data: dict = field(default_factory=dict)
    lead_captured: bool = False
    stage: str = "greeting"   # greeting | conversing | lead_capture | escalated
    first_seen: float = field(default_factory=time.time)
    last_active: float = field(default_factory=time.time)

    def add_message(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content, "ts": time.time()})
        self.last_active = time.time()
        # Keep last 20 messages to avoid context bloat
        if len(self.messages) > 20:
            self.messages = self.messages[-20:]

    def get_history(self) -> list[dict]:
        """Return messages in OpenAI/Anthropic format (no timestamps)."""
        return [{"role": m["role"], "content": m["content"]} for m in self.messages]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ConversationState":
        return cls(**data)


@dataclass
class Lead:
    phone_number: str
    name: str = ""
    service_interest: str = ""
    preferred_time: str = ""
    raw_conversation_summary: str = ""
    captured_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)


class BaseStorage(ABC):
    @abstractmethod
    def get_conversation(self, phone: str) -> Optional[ConversationState]: ...

    @abstractmethod
    def save_conversation(self, state: ConversationState) -> None: ...

    @abstractmethod
    def delete_conversation(self, phone: str) -> None: ...

    @abstractmethod
    def save_lead(self, lead: Lead) -> None: ...

    @abstractmethod
    def get_all_leads(self) -> list[Lead]: ...


class MemoryStorage(BaseStorage):
    """In-memory storage — fine for testing and single-instance deploys without Redis."""
    def __init__(self):
        self._conversations: dict[str, ConversationState] = {}
        self._leads: list[Lead] = []

    def get_conversation(self, phone: str) -> Optional[ConversationState]:
        state = self._conversations.get(phone)
        if state and (time.time() - state.last_active) > CONVERSATION_TTL:
            del self._conversations[phone]
            return None
        return state

    def save_conversation(self, state: ConversationState) -> None:
        self._conversations[phone := state.phone_number] = state

    def delete_conversation(self, phone: str) -> None:
        self._conversations.pop(phone, None)

    def save_lead(self, lead: Lead) -> None:
        self._leads.append(lead)
        logger.info(f"Lead captured: {lead.phone_number} — {lead.service_interest}")

    def get_all_leads(self) -> list[Lead]:
        return list(self._leads)


class RedisStorage(BaseStorage):
    """Redis-backed storage for production. Conversations expire automatically."""

    def __init__(self, redis_url: str):
        try:
            import redis
            self._r = redis.from_url(redis_url, decode_responses=True)
            self._r.ping()
            logger.info("Redis connected")
        except Exception as e:
            raise RuntimeError(f"Redis connection failed ({redis_url}): {e}")

    def _conv_key(self, phone: str) -> str:
        return f"wa:conv:{phone}"

    def _leads_key(self) -> str:
        return "wa:leads"

    def get_conversation(self, phone: str) -> Optional[ConversationState]:
        raw = self._r.get(self._conv_key(phone))
        if not raw:
            return None
        try:
            return ConversationState.from_dict(json.loads(raw))
        except Exception as e:
            logger.error(f"Failed to deserialise conversation for {phone}: {e}")
            return None

    def save_conversation(self, state: ConversationState) -> None:
        key = self._conv_key(state.phone_number)
        self._r.setex(key, CONVERSATION_TTL, json.dumps(state.to_dict()))

    def delete_conversation(self, phone: str) -> None:
        self._r.delete(self._conv_key(phone))

    def save_lead(self, lead: Lead) -> None:
        self._r.rpush(self._leads_key(), json.dumps(lead.to_dict()))
        logger.info(f"Lead saved to Redis: {lead.phone_number}")

    def get_all_leads(self) -> list[Lead]:
        raw_list = self._r.lrange(self._leads_key(), 0, -1)
        leads = []
        for raw in raw_list:
            try:
                leads.append(Lead(**json.loads(raw)))
            except Exception:
                pass
        return leads


def create_storage(settings) -> BaseStorage:
    if settings.storage_backend == "redis":
        try:
            return RedisStorage(settings.redis_url)
        except RuntimeError as e:
            logger.warning(f"Redis unavailable, falling back to memory storage: {e}")
            return MemoryStorage()
    return MemoryStorage()
