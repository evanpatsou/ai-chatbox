"""Application settings, loaded from environment variables."""
import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # gpt-4o-mini is fast + cheap and very capable at tool calling, which makes it
    # a strong default for an orchestration loop. Override via env for higher quality.
    MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Hard cap on tool-calling rounds per user turn. Prevents runaway loops and
    # bounds latency/cost. 5 is plenty for "search -> refine -> answer".
    MAX_TOOL_ROUNDS: int = int(os.getenv("MAX_TOOL_ROUNDS", "5"))

    # Max rows any single tool call may return. THE key knob for keeping the
    # context window small even when the underlying table has 10k+ items.
    MAX_RESULTS_PER_QUERY: int = int(os.getenv("MAX_RESULTS_PER_QUERY", "8"))

    # Comma-separated origins allowed to call the API (your website).
    ALLOWED_ORIGINS: list[str] = os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:5173"
    ).split(",")


settings = Settings()
