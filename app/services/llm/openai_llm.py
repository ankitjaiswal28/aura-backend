import openai

from .base import MAX_RETRIES, MAX_TOKENS, TIMEOUT_SECONDS, LLMError, Outcome


class OpenAILLM:
    def __init__(self, api_key, model, client=None):
        self.model = model
        self._client = client or openai.AsyncOpenAI(
            api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=MAX_RETRIES)

    async def stream_reply(self, system, messages):
        outcome = None
        refused = False
        try:
            stream = await self._client.responses.create(
                model=self.model,
                instructions=system,
                input=messages,
                max_output_tokens=MAX_TOKENS,
                stream=True,
                store=False,
            )
            async for event in stream:
                if event.type == "response.output_text.delta":
                    yield event.delta
                elif event.type == "response.refusal.delta":
                    refused = True
                elif event.type == "response.completed":
                    outcome = Outcome.COMPLETE
                elif event.type == "response.incomplete":
                    outcome = Outcome.CUT_OFF
                elif event.type in ("response.failed", "error"):
                    raise LLMError(event.type)
        except openai.APIError as error:
            raise LLMError(type(error).__name__) from error
        if refused:
            yield Outcome.REFUSED
        elif outcome:
            yield outcome
        else:
            raise LLMError("the reply stream ended early")
