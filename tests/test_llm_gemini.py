import asyncio
from types import SimpleNamespace

import httpx2
import pytest
from google.genai import errors

from app.services.llm import create_llm
from app.services.llm.base import LLMError, Outcome
from app.services.llm.gemini import GeminiLLM

MESSAGES = [
    {"role": "user", "content": "नमस्ते"},
    {"role": "assistant", "content": "हाँ"},
    {"role": "user", "content": "और?"},
]


def chunk(text=None, finish=None, block=None):
    candidates = [SimpleNamespace(finish_reason=finish)]
    feedback = SimpleNamespace(block_reason=block) if block else None
    return SimpleNamespace(text=text, candidates=None if block else candidates, prompt_feedback=feedback)


class Client:
    def __init__(self, chunks=(), error=None):
        self.calls, self.chunks, self.error = [], chunks, error
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content_stream=self.generate))

    async def generate(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error

        async def stream():
            for item in self.chunks:
                yield item
        return stream()


def reply(client):
    async def collect():
        llm = GeminiLLM("k", "gemini-3.5-flash-lite", client=client)
        return [item async for item in llm.stream_reply("system", MESSAGES)]
    return asyncio.run(collect())


def test_streams_text_then_complete():
    client = Client([chunk("Hel"), chunk("lo", finish="STOP")])

    assert reply(client) == ["Hel", "lo", Outcome.COMPLETE]

    call = client.calls[0]
    assert call["model"] == "gemini-3.5-flash-lite"
    assert [item["role"] for item in call["contents"]] == ["user", "model", "user"]
    assert call["contents"][0]["parts"] == [{"text": "नमस्ते"}]
    assert call["config"].system_instruction == "system"
    assert call["config"].max_output_tokens == 4000


@pytest.mark.parametrize("chunks, outcome", [
    ([chunk("Hi", finish="MAX_TOKENS")], Outcome.CUT_OFF),
    ([chunk(finish="SAFETY")], Outcome.REFUSED),
    ([chunk(block="SAFETY")], Outcome.REFUSED),
])
def test_outcomes(chunks, outcome):
    assert reply(Client(chunks))[-1] == outcome


@pytest.mark.parametrize("client", [
    Client([chunk("Hi")]),
    Client([chunk("Hi", finish="MALFORMED_RESPONSE")]),
    Client(error=errors.APIError(429, {"error": {"message": "slow down"}})),
    Client(error=httpx2.ConnectError("offline")),
], ids=["no-finish", "odd-finish", "api-error", "network"])
def test_failures(client):
    with pytest.raises(LLMError):
        reply(client)


def test_settings_pick_gemini():
    llm = create_llm({"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": "k", "LLM_MODEL": "gemini-3.5-flash-lite"})
    assert isinstance(llm, GeminiLLM) and llm.model == "gemini-3.5-flash-lite"
