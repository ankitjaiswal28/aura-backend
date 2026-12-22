import io
import sys
import wave
from pathlib import Path
from types import SimpleNamespace

from faster_whisper.audio import decode_audio

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import transcribe  # noqa: E402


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
    assert model.kwargs == {"vad_filter": True}


def test_model_defaults_to_small_and_can_be_changed(tmp_path):
    names = []

    def load(name):
        names.append(name)
        return FakeModel()

    transcribe.main([audio_file(tmp_path)], load=load)
    transcribe.main([audio_file(tmp_path), "--model", "base"], load=load)

    assert names == ["small", "base"]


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
