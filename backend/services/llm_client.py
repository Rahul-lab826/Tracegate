import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openrouter import ChatOpenRouter

load_dotenv()

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_OPENROUTER_MODEL = "openrouter/free"


def get_llm_metadata() -> dict[str, str]:
    """Return the active LLM provider and model name without exposing secrets."""
    provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
    google_key = os.getenv("GOOGLE_API_KEY")
    openrouter_key = os.getenv("OPENROUTER_API_KEY")

    if provider == "openrouter" or (not google_key and openrouter_key):
        return {
            "provider": "OpenRouter",
            "model": os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL),
        }

    if google_key:
        return {
            "provider": "Google Gemini",
            "model": (
                os.getenv("GEMINI_MODEL")
                or os.getenv("EMINI_MODEL")
                or DEFAULT_GEMINI_MODEL
            ),
        }

    return {
        "provider": "unconfigured",
        "model": "none",
    }


def get_llm():
    """Return the configured LLM client (Gemini by default, OpenRouter fallback)."""
    provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
    google_key = os.getenv("GOOGLE_API_KEY")
    openrouter_key = os.getenv("OPENROUTER_API_KEY")

    if provider != "openrouter" and google_key:
        model_name = (
            os.getenv("GEMINI_MODEL")
            or os.getenv("EMINI_MODEL")
            or DEFAULT_GEMINI_MODEL
        )
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=google_key,
            temperature=0,
            max_retries=2,
        )

    if openrouter_key:
        model_name = os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL)
        return ChatOpenRouter(
            model=model_name,
            api_key=openrouter_key,
            max_retries=2,
        )

    raise ValueError(
        "Missing LLM API key: set GOOGLE_API_KEY (recommended) or OPENROUTER_API_KEY in .env"
    )
