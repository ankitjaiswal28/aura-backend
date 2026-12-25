import io
import wave
from types import SimpleNamespace

import pytest

from app.services import stt_service


def wav(seconds):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(16000)
        f.writeframes(b"\x00\x00" * int(16000 * seconds))
    return buf.getvalue()


class Model:
    def __init__(self, *texts):
        self.texts = texts

    def transcribe(self, audio, **options):
        return iter([SimpleNamespace(text=t) for t in self.texts]), None


def test_joins_segments():
    assert stt_service.transcribe_bytes(Model(" नमस्ते ", " AURA "), wav(1)) == "नमस्ते AURA"


def test_silence_gives_empty_text():
    assert stt_service.transcribe_bytes(Model(), wav(1)) == ""


@pytest.mark.parametrize("audio", [b"", b"not audio", wav(61), b"x" * (5 * 1024 * 1024 + 1)],
                         ids=["empty", "garbage", "too-long", "too-large"])
def test_bad_recordings_are_refused(audio):
    with pytest.raises(stt_service.BadAudio):
        stt_service.transcribe_bytes(Model("x"), audio)


def test_a_long_recording_is_refused_before_it_is_fully_decoded(monkeypatch):
    from faster_whisper import audio

    def decode(*args, **kwargs):
        raise AssertionError("decoded the whole file")

    monkeypatch.setattr(audio, "decode_audio", decode)
    with pytest.raises(stt_service.BadAudio, match="too long"):
        stt_service.transcribe_bytes(Model("x"), wav(61))
