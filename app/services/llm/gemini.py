from google import genai
from google.genai import types

from .base import MAX_TOKENS, TIMEOUT_SECONDS, LLMError, Outcome

REFUSALS = {"SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII"}


class GeminiLLM:
    def __init__(self, api_key, model, client=None):
        self.model = model
        self._client = client or genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000))

    async def stream_reply(self, system, messages):
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ]
        config = types.GenerateContentConfig(system_instruction=system, max_output_tokens=MAX_TOKENS)
        finish = None
        blocked = False
        try:
            stream = await self._client.aio.models.generate_content_stream(
                model=self.model, contents=contents, config=config)
            async for chunk in stream:
                if chunk.prompt_feedback and chunk.prompt_feedback.block_reason:
                    blocked = True
                if chunk.candidates and chunk.candidates[0].finish_reason:
                    reason = chunk.candidates[0].finish_reason
                    finish = getattr(reason, "value", reason)
                if chunk.text:
                    yield chunk.text
        # The SDK lets its HTTP library's own errors through, and which library it
        # uses depends on what is installed.
        except Exception as error:
            raise LLMError(type(error).__name__) from error
        if blocked or finish in REFUSALS:
            yield Outcome.REFUSED
        elif finish == "STOP":
            yield Outcome.COMPLETE
        elif finish == "MAX_TOKENS":
            yield Outcome.CUT_OFF
        else:
            raise LLMError(f"the reply ended with {finish or 'no finish reason'}")
