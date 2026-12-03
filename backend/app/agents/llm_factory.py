"""Google Gemini LLM wrapper with graceful fallback when API key is absent."""

import logging
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config.settings import get_settings

logger = logging.getLogger(__name__)


def get_gemini_llm(temperature: float = 0.2) -> ChatGoogleGenerativeAI | None:
    """Instantiate ChatGoogleGenerativeAI if GEMINI_API_KEY is configured."""
    settings = get_settings()
    api_key = (settings.GEMINI_API_KEY or "").strip()
    if not api_key or api_key.startswith("your-"):
        return None
    try:
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=api_key,
            temperature=temperature,
        )
    except Exception as exc:
        logger.warning("Failed to initialize Gemini LLM: %s", exc)
        return None


def invoke_gemini(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str | None:
    """Invoke Gemini safely, returning None if unavailable or on error."""
    llm = get_gemini_llm(temperature=temperature)
    if llm is None:
        return None
    try:
        response = llm.invoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]
        )
        content = getattr(response, "content", None)
        if isinstance(content, list):
            parts = [str(item.get("text", item)) if isinstance(item, dict) else str(item) for item in content]
            return "\n".join(parts).strip()
        return str(content).strip() if content else None
    except Exception as exc:
        logger.warning("Gemini invocation failed; using analytical fallback: %s", exc)
        return None
