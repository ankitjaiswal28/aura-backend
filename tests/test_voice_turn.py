import asyncio

import pytest

from app.services.llm.base import LLMError, Outcome
from app.services.llm.prompt import SYSTEM_PROMPT
from app.services.stt_service import BadAudio
from app.services.voice_turn import VoiceServices, run_turn, split_sentences


class LLM:
    def __init__(self, *items):
        self.items = items or ("ठीक है। ", "Meeting कल है", Outcome.COMPLETE)
        self.calls = []

    async def stream_reply(self, system, messages):
        self.calls.append((system, list(messages)))
        for item in self.items:
            if isinstance(item, Exception):
                raise item
            yield item


def services(llm=None, heard="नमस्ते", transcribe=None, synthesize=None):
    return VoiceServices(
        transcribe=transcribe or (lambda audio: heard),
        synthesize=synthesize or (lambda text: b"WAV:" + text.encode()),
        llm=llm or LLM())


def turn(svc, history=None):
    async def collect():
        return [event async for event in run_turn(svc, history if history is not None else [], b"audio")]
    return asyncio.run(collect())


def kinds(events):
    return ["bytes" if isinstance(e, bytes) else e["type"] for e in events]


def test_splits_on_english_and_hindi_endings():
    assert split_sentences("ठीक है। Meeting 3.5 बजे है? And") == (["ठीक है।", "Meeting 3.5 बजे है?"], "And")


def test_message_order():
    events = turn(services())

    assert kinds(events) == ["status", "transcript", "reply_delta", "audio", "bytes",
                             "reply_delta", "audio", "bytes", "done"]
    assert events[0]["stage"] == "transcribing" and events[1]["text"] == "नमस्ते"
    assert [e["seq"] for e in events if isinstance(e, dict) and e["type"] == "audio"] == [1, 2]
    assert events[-2] == "WAV:Meeting कल है".encode()


def test_newline_ends_a_sentence():
    events = turn(services(LLM("one\ntwo", Outcome.COMPLETE)))

    assert [e for e in events if isinstance(e, bytes)] == [b"WAV:one", b"WAV:two"]


def test_follow_up_sends_the_earlier_turn():
    llm, history = LLM("Yes.", Outcome.COMPLETE), []

    turn(services(llm, heard="first"), history)
    turn(services(llm, heard="second"), history)

    system, messages = llm.calls[1]
    assert system == SYSTEM_PROMPT
    assert messages == [
        {"role": "user", "content": "first"},
        {"role": "assistant", "content": "Yes."},
        {"role": "user", "content": "second"}]


def test_history_keeps_twenty_turns():
    history = []
    for number in range(25):
        turn(services(heard=str(number)), history)

    assert len(history) == 40 and history[0]["content"] == "5"


def refuse(audio):
    raise BadAudio("The recording is too long.")


@pytest.mark.parametrize("svc, code", [
    (services(transcribe=refuse), "bad_audio"),
    (services(heard=""), "no_speech"),
    (services(LLM(LLMError("secret detail"))), "llm_failed"),
    (services(LLM(Outcome.COMPLETE)), "llm_failed"),
    (services(LLM("Half", Outcome.CUT_OFF)), "reply_cut_off"),
    (services(LLM(Outcome.REFUSED)), "reply_refused"),
], ids=["bad-audio", "silence", "provider", "empty", "cut-off", "refused"])
def test_errors_end_the_turn_and_leave_history_alone(svc, code):
    history = [{"role": "user", "content": "old"}]

    events = turn(svc, history)

    assert events[-1]["type"] == "error" and events[-1]["code"] == code
    assert "done" not in kinds(events)
    assert "secret detail" not in events[-1]["message"]
    assert history == [{"role": "user", "content": "old"}]


def test_tts_failure_keeps_the_text():
    def synthesize(text):
        raise RuntimeError("no voice")

    events = turn(services(LLM("One. ", "Two. ", "Three", Outcome.COMPLETE), synthesize=synthesize))

    errors = [e for e in events if e["type"] == "error"]
    assert [e["code"] for e in errors] == ["tts_failed"]
    assert [e["text"] for e in events if e["type"] == "reply_delta"] == ["One. ", "Two. ", "Three"]
    assert events[-1]["type"] == "done"


def test_log_keeps_the_cause_of_a_model_failure(caplog):
    events = turn(services(LLM(LLMError("AuthenticationError")), heard="बिल कितना है"))

    assert "AuthenticationError" in caplog.text and "बिल" not in caplog.text
    assert events[-1]["message"] == "The model could not answer."
