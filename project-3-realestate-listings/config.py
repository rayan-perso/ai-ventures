"""Config for the real estate listing generator."""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")


class Config:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-haiku-20240307")
    OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", "./output"))
    AGENCY_NAME: str = os.getenv("AGENCY_NAME", "My Agency")
    MAX_COST_USD: float = float(os.getenv("MAX_COST_USD", "5.00"))

    COST_PER_1K_INPUT = {
        "gpt-4o-mini": 0.000150,
        "gpt-4o": 0.005,
        "claude-haiku-20240307": 0.00025,
    }
    COST_PER_1K_OUTPUT = {
        "gpt-4o-mini": 0.000600,
        "gpt-4o": 0.015,
        "claude-haiku-20240307": 0.00125,
    }

    @classmethod
    def active_provider(cls) -> str:
        if cls.OPENAI_API_KEY:
            return "openai"
        if cls.ANTHROPIC_API_KEY:
            return "anthropic"
        return "none"

    @classmethod
    def validate(cls) -> None:
        if cls.active_provider() == "none":
            print("ERROR: No LLM API key. Set OPENAI_API_KEY in .env")
            sys.exit(1)
        cls.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def estimate_cost(cls, input_tokens: int, output_tokens: int) -> float:
        model = cls.OPENAI_MODEL if cls.active_provider() == "openai" else cls.ANTHROPIC_MODEL
        return (
            cls.COST_PER_1K_INPUT.get(model, 0.001) * input_tokens / 1000
            + cls.COST_PER_1K_OUTPUT.get(model, 0.002) * output_tokens / 1000
        )
