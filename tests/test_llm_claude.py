import asyncio
from types import SimpleNamespace

import anthropic
import pytest

from app.services.llm.base import LLMError, Outcome
from app.services.llm.claude import ClaudeLLM

MESSAGES = [{"role": "user", "content": "नमस्ते"}]


class Stream:
    def __init__(self, texts, stop_reason):
        self.texts, self.stop_reason = texts, stop_reason

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    @property
    def text_stream(self):
        async def pieces():
            for text in self.texts:
                yield text
        return pieces()

    async def get_final_message(self):
        return SimpleNamespace(stop_reason=self.stop_reason)


class Client:
    def __init__(self, texts=("Hel", "lo"), stop_reason="end_turn", error=None):
        self.calls, self.beta_calls, self.error = [], [], error
        self.messages = SimpleNamespace(stream=self._record(self.calls, texts, stop_reason))
        self.beta = SimpleNamespace(
            messages=SimpleNamespace(stream=self._record(self.beta_calls, texts, stop_reason)))

    def _record(self, calls, texts, stop_reason):
        def stream(**kwargs):
            calls.append(kwargs)
            if self.error:
                raise self.error
            return Stream(texts, stop_reason)
        return stream


def reply(llm):
    async def collect():
        return [item async for item in llm.stream_reply("system", MESSAGES)]
    return asyncio.run(collect())


def test_streams_text_then_complete():
    client = Client()

    assert reply(ClaudeLLM("k", "claude-haiku-5-5", client=client)) == ["Hel", "lo", Outcome.COMPLETE]

    call = client.calls[0]
    assert call["system"] == "system" and call["messages"] == MESSAGES
    assert call["model"] == "claude-haiku-5-5"
    assert call["output_config"] == {"effort": "low"} and call["max_tokens"] == 4000
    assert "fallbacks" not in call and client.beta_calls == []


@pytest.mark.parametrize("stop_reason, outcome", [("max_tokens", Outcome.CUT_OFF), ("refusal", Outcome.REFUSED)])
def test_stop_reasons(stop_reason, outcome):
    llm = ClaudeLLM("k", "claude-haiku-5-5", client=Client(stop_reason=stop_reason))
    assert reply(llm)[-1] == outcome


def test_sdk_errors_become_llm_error():
    client = Client(error=anthropic.APIConnectionError(request=None))
    with pytest.raises(LLMError):
        reply(ClaudeLLM("k", "claude-haiku-5-5", client=client))


@pytest.mark.parametrize("model", ["claude-sonnet-5-6", "claude-opus-5-6"])
def test_bigger_models_ask_for_fallback(model):
    client = Client()

    reply(ClaudeLLM("k", model, client=client))

    assert client.calls == []
    assert client.beta_calls[0]["betas"] == ["server-side-fallback-2026-07-01"]
    assert client.beta_calls[0]["fallbacks"] == "default"


@pytest.mark.parametrize("stop_reason, outcome", [
    ("stop_sequence", Outcome.COMPLETE), ("model_context_window_exceeded", Outcome.CUT_OFF)])
def test_other_stop_reasons(stop_reason, outcome):
    llm = ClaudeLLM("k", "claude-haiku-5-5", client=Client(stop_reason=stop_reason))
    assert reply(llm)[-1] == outcome


@pytest.mark.parametrize("stop_reason", [None, "pause_turn"])
def test_unknown_ending_is_a_failure(stop_reason):
    with pytest.raises(LLMError):
        reply(ClaudeLLM("k", "claude-haiku-5-5", client=Client(stop_reason=stop_reason)))
