from app.services import tts_service


class Voice:
    def synthesize_wav(self, text, f):
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(22050)
        f.writeframes(b"\x00\x00")


def test_picks_voice_by_script(monkeypatch):
    monkeypatch.delenv("PIPER_VOICE", raising=False)
    monkeypatch.delenv("PIPER_VOICE_HI", raising=False)
    assert tts_service.voice_for("कल meeting है") == "hi_IN-pratham-medium"
    assert tts_service.voice_for("Hello") == "en_US-ryan-medium"


def test_returns_wav_and_loads_each_voice_once(tmp_path, monkeypatch):
    monkeypatch.delenv("PIPER_VOICE", raising=False)
    loaded = []
    speaker = tts_service.Speaker(load=lambda p: loaded.append(p.name) or Voice(), voices_dir=tmp_path)
    assert speaker.synthesize("Hi")[:4] == b"RIFF"
    speaker.synthesize("Bye")
    assert loaded == ["en_US-ryan-medium.onnx"]
