"""
LLM abstraction layer — wraps OpenAI (and Ollama via OpenAI-compatible API), Anthropic with retry logic,
token tracking, and cost estimation. Swap providers without touching business logic.
"""
import logging
from dataclasses import dataclass, field
from typing import Optional

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from config import Config

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    model: str = ""


@dataclass
class UsageTracker:
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    call_count: int = 0

    def add(self, resp: LLMResponse) -> None:
        self.total_input_tokens += resp.input_tokens
        self.total_output_tokens += resp.output_tokens
        self.total_cost_usd += resp.cost_usd
        self.call_count += 1

    def summary(self) -> str:
        return (
            f"API calls: {self.call_count} | "
            f"Tokens: {self.total_input_tokens:,} in / {self.total_output_tokens:,} out | "
            f"Cost: ${self.total_cost_usd:.4f}"
        )


# Global usage tracker for the session
usage = UsageTracker()


def _make_openai_client():
    try:
        from openai import OpenAI
        return OpenAI(api_key=Config.OPENAI_API_KEY)
    except ImportError:
        raise RuntimeError("openai package not installed. Run: pip install openai")


def _make_ollama_client():
    """Create an OpenAI client pointed at local Ollama instance."""
    try:
        from openai import OpenAI
        return OpenAI(
            base_url=Config.OLLAMA_BASE_URL,
            api_key=Config.OLLAMA_API_KEY,
        )
    except ImportError:
        raise RuntimeError("openai package not installed. Run: pip install openai")


def _make_anthropic_client():
    try:
        import anthropic
        return anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)
    except ImportError:
        raise RuntimeError("anthropic package not installed. Run: pip install anthropic")


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=retry_if_exception_type(Exception),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def chat(
    system: str,
    user: str,
    temperature: float = 0.8,
    max_tokens: int = 1000,
) -> LLMResponse:
    """
    Single chat completion. Retries up to 3x with exponential backoff.
    Tracks token usage globally via `usage` tracker.
    """
    provider = Config.active_provider()

    if provider == "ollama":
        client = _make_ollama_client()
        resp = client.chat.completions.create(
            model=Config.OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        in_tok = resp.usage.prompt_tokens if resp.usage else 0
        out_tok = resp.usage.completion_tokens if resp.usage else 0
        cost = 0.0  # Local model — no cost
        result = LLMResponse(
            content=resp.choices[0].message.content.strip(),
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=cost,
            model=Config.OLLAMA_MODEL,
        )

    elif provider == "openai":
        client = _make_openai_client()
        resp = client.chat.completions.create(
            model=Config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        in_tok = resp.usage.prompt_tokens
        out_tok = resp.usage.completion_tokens
        cost = Config.estimate_cost(in_tok, out_tok)
        result = LLMResponse(
            content=resp.choices[0].message.content.strip(),
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=cost,
            model=Config.OPENAI_MODEL,
        )

    elif provider == "anthropic":
        client = _make_anthropic_client()
        resp = client.messages.create(
            model=Config.ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            temperature=temperature,
        )
        in_tok = resp.usage.input_tokens
        out_tok = resp.usage.output_tokens
        cost = Config.estimate_cost(in_tok, out_tok)
        result = LLMResponse(
            content=resp.content[0].text.strip(),
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=cost,
            model=Config.ANTHROPIC_MODEL,
        )
    else:
        raise RuntimeError("No LLM provider configured.")

    # Guard: fail fast if we're burning too much (skip for local/free providers)
    usage.add(result)
    if provider != "ollama" and usage.total_cost_usd > Config.MAX_COST_USD:
        raise RuntimeError(
            f"Cost guardrail hit: ${usage.total_cost_usd:.4f} exceeds limit of ${Config.MAX_COST_USD:.2f}. "
            "Increase MAX_COST_USD in .env if intentional."
        )

    logger.debug(f"LLM call ({provider}): {in_tok} in / {out_tok} out / ${cost:.4f}")
    return result
