import io
import sys
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest
from faster_whisper.audio import decode_audio

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import transcribe  # noqa: E402


@pytest.fixture(autouse=True)
def no_real_env(monkeypatch):
    # Tests must not depend on the developer's own .env file.
    monkeypatch.setattr(transcribe, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("WHISPER_MODEL", raising=False)
    monkeypatch.delenv("WHISPER_LANGUAGE", raising=False)


def segment(start, end, text):
    return SimpleNamespace(start=start, end=end, text=text)


class FakeModel:
    def __init__(self, segments=(), language="en"):
        self.segments = segments
        self.language = language
        self.kwargs = None

    def transcribe(self, path, **kwargs):
        self.kwargs = kwargs
        info = SimpleNamespace(language=self.language, language_probability=0.9, duration=4.0)
        return iter(self.segments), info


def audio_file(tmp_path):
    path = tmp_path / "clip.wav"
    path.write_bytes(b"x")
    return str(path)


def test_prints_timestamped_lines_summary_and_full_text(tmp_path, capsys):
    model = FakeModel([segment(0.0, 2.0, " Hello"), segment(2.0, 3661.5, " world.")])

    code = transcribe.main([audio_file(tmp_path)], load=lambda name: model)

    out = capsys.readouterr().out
    assert code == 0
    assert "[00:00:00 -> 00:00:02] Hello" in out
    assert "[00:00:02 -> 01:01:01] world." in out
    assert "Language: en (90%)" in out
    assert "Text: Hello world." in out


def test_model_defaults_to_turbo_and_can_be_changed(tmp_path):
    names = []

    def load(name):
        names.append(name)
        return FakeModel()

    transcribe.main([audio_file(tmp_path)], load=load)
    transcribe.main([audio_file(tmp_path), "--model", "base"], load=load)

    assert names == ["large-v3-turbo", "base"]


def test_each_line_is_printed_before_the_next_is_transcribed(tmp_path, capsys):
    seen = []

    def segments():
        yield segment(0, 1, "first")
        seen.append(capsys.readouterr().out)
        yield segment(1, 2, "second")

    transcribe.main([audio_file(tmp_path)], load=lambda name: FakeModel(segments()))

    assert "first" in seen[0]


def test_silent_recording_says_so(tmp_path, capsys):
    code = transcribe.main([audio_file(tmp_path)], load=lambda name: FakeModel())

    assert code == 0
    assert "No speech detected." in capsys.readouterr().out


def test_missing_file_fails_without_loading_the_model(tmp_path, capsys):
    def load(name):
        raise AssertionError("model must not load")

    code = transcribe.main([str(tmp_path / "nope.m4a")], load=load)

    assert code == 2
    assert "File not found" in capsys.readouterr().err


def test_unreadable_audio_gives_a_message_not_a_traceback(tmp_path, capsys):
    class BrokenModel:
        def transcribe(self, path, **kwargs):
            raise ValueError("Invalid data found")

    code = transcribe.main([audio_file(tmp_path)], load=lambda name: BrokenModel())

    assert code == 1
    assert "Could not transcribe" in capsys.readouterr().err


def test_hindi_text_prints_on_a_cp1252_stream(tmp_path, monkeypatch):
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    model = FakeModel([segment(0, 1, "नमस्ते")], language="hi")

    code = transcribe.main([audio_file(tmp_path)], load=lambda name: model)
    sys.stdout.flush()

    assert code == 0
    assert "नमस्ते" in raw.getvalue().decode("utf-8")


def test_installed_libraries_can_decode_audio(tmp_path):
    # faster-whisper 1.2.1 breaks with av 19, which the fake model above cannot catch.
    path = tmp_path / "silence.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b"\x00\x00" * 16000)

    assert len(decode_audio(str(path))) == 16000


def test_default_model_comes_from_whisper_model_setting(tmp_path, monkeypatch):
    monkeypatch.setenv("WHISPER_MODEL", "medium")
    names = []

    def load(name):
        names.append(name)
        return FakeModel()

    transcribe.main([audio_file(tmp_path)], load=load)
    transcribe.main([audio_file(tmp_path), "--model", "base"], load=load)

    assert names == ["medium", "base"]


def test_download_fetches_the_model_without_audio(monkeypatch, capsys):
    monkeypatch.setenv("WHISPER_MODEL", "medium")
    names = []

    code = transcribe.main(["--download"], load=names.append)

    assert code == 0
    assert names == ["medium"]
    assert "medium" in capsys.readouterr().out


def test_no_audio_and_no_download_is_an_error():
    with pytest.raises(SystemExit) as error:
        transcribe.main([], load=lambda name: FakeModel())

    assert error.value.code == 2


def test_listens_for_hindi_mixed_with_english_by_default(tmp_path):
    model = FakeModel()

    transcribe.main([audio_file(tmp_path)], load=lambda name: model)

    assert model.kwargs["language"] == "hi"
    assert model.kwargs["beam_size"] == 1
    assert model.kwargs["vad_filter"] is True
    assert "meeting" in model.kwargs["initial_prompt"]


def test_language_setting_auto_leaves_detection_to_whisper(tmp_path, monkeypatch):
    monkeypatch.setenv("WHISPER_LANGUAGE", "auto")
    model = FakeModel()

    transcribe.main([audio_file(tmp_path)], load=lambda name: model)

    assert model.kwargs == {"vad_filter": True, "beam_size": 1}


def test_another_language_gets_no_hindi_prompt(tmp_path, monkeypatch):
    monkeypatch.setenv("WHISPER_LANGUAGE", "en")
    model = FakeModel()

    transcribe.main([audio_file(tmp_path)], load=lambda name: model)

    assert model.kwargs == {"vad_filter": True, "beam_size": 1, "language": "en"}


@pytest.mark.parametrize("cores, threads", [(12, 8), (4, 4)])
def test_model_uses_up_to_eight_threads(monkeypatch, cores, threads):
    seen = {}
    monkeypatch.setattr("faster_whisper.WhisperModel", lambda name, **kwargs: seen.update(kwargs))
    monkeypatch.setattr(transcribe.os, "cpu_count", lambda: cores)

    transcribe.load_model("large-v3-turbo")

    assert seen["cpu_threads"] == threads
