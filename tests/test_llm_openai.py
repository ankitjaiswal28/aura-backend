import asyncio
from types import SimpleNamespace

import httpx2
import openai
import pytest

from app.services.llm import create_llm
from app.services.llm.base import LLMError, Outcome
from app.services.llm.openai_llm import OpenAILLM

MESSAGES = [{"role": "user", "content": "नमस्ते"}]


def event(kind, delta=None):
    return SimpleNamespace(type=kind, delta=delta)


TEXT = [event("response.output_text.delta", "Hel"), event("response.output_text.delta", "lo")]


class Client:
    def __init__(self, events=(), error=None):
        self.calls, self.events, self.error = [], events, error
        self.responses = SimpleNamespace(create=self.create)

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error

        async def stream():
            for item in self.events:
                yield item
        return stream()


def reply(client):
    async def collect():
        llm = OpenAILLM("k", "gpt-6-luna", client=client)
        return [item async for item in llm.stream_reply("system", MESSAGES)]
    return asyncio.run(collect())


def test_streams_text_then_complete():
    client = Client([*TEXT, event("response.completed")])

    assert reply(client) == ["Hel", "lo", Outcome.COMPLETE]

    call = client.calls[0]
    assert call["instructions"] == "system" and call["input"] == MESSAGES
    assert call["model"] == "gpt-6-luna"
    assert call["stream"] is True and call["store"] is False and call["max_output_tokens"] == 4000


@pytest.mark.parametrize("events, outcome", [
    ([*TEXT, event("response.incomplete")], Outcome.CUT_OFF),
    ([event("response.refusal.delta", "No"), event("response.completed")], Outcome.REFUSED),
])
def test_outcomes(events, outcome):
    assert reply(Client(events))[-1] == outcome


@pytest.mark.parametrize("client", [
    Client([event("response.failed")]),
    Client([event("error")]),
    Client(TEXT),
    Client(error=openai.APIConnectionError(request=httpx2.Request("POST", "https://api.openai.com"))),
], ids=["failed", "error-event", "no-final-event", "sdk-error"])
def test_failures(client):
    with pytest.raises(LLMError):
        reply(client)


def test_settings_pick_openai():
    llm = create_llm({"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "k", "LLM_MODEL": "gpt-6-luna"})
    assert isinstance(llm, OpenAILLM) and llm.model == "gpt-6-luna"
