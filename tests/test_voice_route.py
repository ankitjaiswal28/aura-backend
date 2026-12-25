import asyncio
import json
import threading

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.services.llm.base import Outcome
from app.services.stt_service import BadAudio
from app.services.voice_turn import VoiceServices
from main import app


class LLM:
    async def stream_reply(self, system, messages):
        yield f"reply to {messages[-1]['content']}."
        yield Outcome.COMPLETE


class StuckLLM:
    def __init__(self):
        self.closed = threading.Event()

    async def stream_reply(self, system, messages):
        try:
            yield "Thinking. "
            await asyncio.sleep(30)
        finally:
            self.closed.set()


def use(monkeypatch, llm=None):
    services = VoiceServices(
        transcribe=lambda audio: audio.decode(), synthesize=lambda text: b"WAV", llm=llm or LLM())
    monkeypatch.setattr(app.state, "voice", services, raising=False)
    monkeypatch.delenv("VOICE_ORIGINS", raising=False)
    return TestClient(app)


def read_turn(ws):
    events = []
    while True:
        message = ws.receive()
        if message.get("bytes") is not None:
            events.append(message["bytes"])
            continue
        events.append(json.loads(message["text"]))
        if events[-1]["type"] in ("done", "error"):
            return events


def test_full_turn_over_websocket(monkeypatch):
    with use(monkeypatch).websocket_connect("/voice") as ws:
        ws.send_bytes(b"hello")
        events = read_turn(ws)

    assert [e["type"] for e in events if isinstance(e, dict)] == [
        "status", "transcript", "reply_delta", "audio", "done"]
    assert b"WAV" in events


@pytest.mark.parametrize("origin", [None, "http://10.0.2.2:11023", "http://localhost:11023"])
def test_allowed_origins_connect(monkeypatch, origin):
    headers = {"origin": origin} if origin else {}
    with use(monkeypatch).websocket_connect("/voice", headers=headers) as ws:
        ws.send_bytes(b"hi")
        assert read_turn(ws)[-1]["type"] == "done"


def test_other_origins_are_closed(monkeypatch):
    with pytest.raises(WebSocketDisconnect) as closed:
        with use(monkeypatch).websocket_connect("/voice", headers={"origin": "http://evil.example"}) as ws:
            ws.receive_text()

    assert closed.value.code == 1008


def test_text_message_is_bad_audio_and_the_connection_stays(monkeypatch):
    with use(monkeypatch).websocket_connect("/voice") as ws:
        ws.send_text("hello")
        assert read_turn(ws)[-1]["code"] == "bad_audio"
        ws.send_bytes(b"next")
        assert read_turn(ws)[-1]["type"] == "done"


def test_two_recordings_are_answered_in_order(monkeypatch):
    with use(monkeypatch).websocket_connect("/voice") as ws:
        ws.send_bytes(b"one")
        ws.send_bytes(b"two")
        heard = [read_turn(ws)[1]["text"] for _ in range(2)]

    assert heard == ["one", "two"]


def test_disconnect_mid_turn_closes_the_model_stream(monkeypatch):
    llm = StuckLLM()
    with use(monkeypatch, llm).websocket_connect("/voice") as ws:
        ws.send_bytes(b"hi")
        while ws.receive_json()["type"] != "reply_delta":
            pass
        ws.close()
        assert llm.closed.wait(5)


def test_a_flood_of_recordings_closes_the_connection(monkeypatch):
    # One being answered and two waiting is already more than the app ever sends.
    llm = StuckLLM()
    with use(monkeypatch, llm).websocket_connect("/voice") as ws:
        ws.send_bytes(b"first")
        while ws.receive_json()["type"] != "reply_delta":
            pass
        for _ in range(3):
            ws.send_bytes(b"more")
        message = ws.receive()
        while message["type"] != "websocket.close":
            message = ws.receive()

    assert message["code"] == 1008
    assert llm.closed.wait(5)
