"""Pick the model provider from the settings."""
from typing import Mapping

PROVIDER_KEYS = {"claude": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}
DEFAULT_CLAUDE_MODEL = "claude-haiku-5-5"


def create_llm(env: Mapping[str, str]):
    provider = (env.get("LLM_PROVIDER") or "claude").strip().lower()
    if provider not in PROVIDER_KEYS:
        raise ValueError(f"LLM_PROVIDER must be one of {', '.join(PROVIDER_KEYS)}, not {provider!r}")
    key_name = PROVIDER_KEYS[provider]
    key = (env.get(key_name) or "").strip()
    if not key or key == "your-api-key-here":
        raise ValueError(f"{key_name} is not set in .env")
    model = (env.get("LLM_MODEL") or "").strip()
    if provider == "claude":
        model = model or DEFAULT_CLAUDE_MODEL
    if not model:
        raise ValueError(f"LLM_MODEL must be set in .env when LLM_PROVIDER is {provider}")

    if provider == "openai":
        from .openai_llm import OpenAILLM

        return OpenAILLM(key, model)
    if provider == "gemini":
        from .gemini import GeminiLLM

        return GeminiLLM(key, model)
    from .claude import ClaudeLLM

    return ClaudeLLM(key, model)
