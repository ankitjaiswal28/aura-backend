import anthropic

from .base import MAX_RETRIES, MAX_TOKENS, TIMEOUT_SECONDS, LLMError, Outcome

# These can decline a request and offer a server-side fallback; Haiku cannot.
FALLBACK_MODELS = {"claude-sonnet-5-6", "claude-opus-5-6"}

OUTCOMES = {
    "end_turn": Outcome.COMPLETE,
    "stop_sequence": Outcome.COMPLETE,
    "max_tokens": Outcome.CUT_OFF,
    "model_context_window_exceeded": Outcome.CUT_OFF,
    "refusal": Outcome.REFUSED,
}


class ClaudeLLM:
    def __init__(self, api_key, model, client=None):
        self.model = model
        self._client = client or anthropic.AsyncAnthropic(
            api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=MAX_RETRIES)

    async def stream_reply(self, system, messages):
        request = {
            "model": self.model,
            "max_tokens": MAX_TOKENS,
            "system": system,
            "messages": messages,
            "output_config": {"effort": "low"},
        }
        stream = self._client.messages.stream
        if self.model in FALLBACK_MODELS:
            stream = self._client.beta.messages.stream
            request.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        try:
            async with stream(**request) as reply:
                async for text in reply.text_stream:
                    yield text
                stop_reason = (await reply.get_final_message()).stop_reason
        except anthropic.APIError as error:
            raise LLMError(type(error).__name__) from error
        if stop_reason not in OUTCOMES:
            raise LLMError(f"the reply ended with {stop_reason or 'no stop reason'}")
        yield OUTCOMES[stop_reason]
