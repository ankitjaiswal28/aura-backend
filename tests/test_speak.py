import io
import sys
import wave
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import speak  # noqa: E402

REAL_VOICE = speak.VOICES_DIR / "en_US-ryan-medium.onnx"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    # Tests must not depend on the developer's own .env file or downloaded voices.
    monkeypatch.setattr(speak, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("PIPER_VOICE", raising=False)
    monkeypatch.delenv("PIPER_VOICE_HI", raising=False)
    voices = tmp_path / "voices"
    voices.mkdir()
    for name in ("en_US-ryan-medium", "en_US-joe-medium", "hi_IN-priyamvada-medium", "hi_IN-rohan-medium"):
        (voices / f"{name}.onnx").write_bytes(b"x")
        (voices / f"{name}.onnx.json").write_bytes(b"x")
    monkeypatch.setattr(speak, "VOICES_DIR", voices)
    monkeypatch.chdir(tmp_path)


class FakeVoice:
    def __init__(self, error=None):
        self.error = error
        self.text = None

    def synthesize_wav(self, text, wav_file):
        self.text = text
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(22050)
        wav_file.writeframes(b"\x00\x00" * 22050)
        if self.error:
            raise self.error


def never_load(path):
    raise AssertionError("voice must not load")


def test_speaks_text_into_output_wav(tmp_path, capsys):
    voice = FakeVoice()

    code = speak.main(["Hello there."], load=lambda path: voice)

    assert code == 0
    assert voice.text == "Hello there."
    with wave.open(str(tmp_path / "output.wav")) as wav:
        assert wav.getnframes() == 22050
    assert "output.wav" in capsys.readouterr().out


def test_voice_comes_from_default_then_setting_then_flag(monkeypatch):
    names = []

    def load(path):
        names.append(path.name)
        return FakeVoice()

    speak.main(["Hi"], load=load)
    monkeypatch.setenv("PIPER_VOICE", "en_US-joe-medium")
    speak.main(["Hi"], load=load)
    speak.main(["Hi", "--voice", "en_US-ryan-medium"], load=load)

    assert names == ["en_US-ryan-medium.onnx", "en_US-joe-medium.onnx", "en_US-ryan-medium.onnx"]


def test_out_creates_the_folder(tmp_path):
    code = speak.main(["Hi", "--out", "clips/hi.wav"], load=lambda path: FakeVoice())

    assert code == 0
    assert (tmp_path / "clips" / "hi.wav").is_file()


def test_missing_voice_says_to_download_it(capsys):
    code = speak.main(["Hi", "--voice", "en_GB-alan-medium"], load=never_load)

    assert code == 2
    assert "--download" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [[], ["   "]])
def test_blank_text_is_an_error(argv):
    with pytest.raises(SystemExit) as error:
        speak.main(argv, load=never_load)

    assert error.value.code == 2


def test_failure_midway_keeps_the_old_file(tmp_path, capsys):
    (tmp_path / "output.wav").write_bytes(b"old")

    code = speak.main(["Hi"], load=lambda path: FakeVoice(RuntimeError("boom")))

    assert code == 1
    assert "boom" in capsys.readouterr().err
    assert (tmp_path / "output.wav").read_bytes() == b"old"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["output.wav", "voices"]


def test_broken_voice_file_gives_a_message(capsys):
    def load(path):
        raise ValueError("bad model")

    assert speak.main(["Hi"], load=load) == 1
    assert "bad model" in capsys.readouterr().err


def test_download_fetches_both_voices_without_text(capsys):
    calls = []

    code = speak.main(["--download"], load=never_load, download=lambda *args: calls.append(args))

    assert code == 0
    assert calls == [("en_US-ryan-medium", speak.VOICES_DIR), ("hi_IN-priyamvada-medium", speak.VOICES_DIR)]
    out = capsys.readouterr().out
    assert "en_US-ryan-medium" in out and "hi_IN-priyamvada-medium" in out


def test_failed_download_gives_a_message(capsys):
    def download(name, folder):
        raise OSError("no network")

    assert speak.main(["--download"], download=download) == 1
    assert "no network" in capsys.readouterr().err


def test_non_latin_path_prints_on_a_cp1252_stream(monkeypatch):
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))

    code = speak.main(["Hi", "--out", "नमस्ते.wav"], load=lambda path: FakeVoice())
    sys.stdout.flush()

    assert code == 0
    assert "नमस्ते" in raw.getvalue().decode("utf-8")


@pytest.mark.skipif(not REAL_VOICE.is_file(), reason="voice not downloaded")
def test_real_voice_produces_speech(tmp_path, monkeypatch):
    # The fake voice above cannot catch a change in the piper-tts API.
    monkeypatch.setattr(speak, "VOICES_DIR", REAL_VOICE.parent)

    assert speak.main(["Hello, I am Aura."]) == 0

    with wave.open(str(tmp_path / "output.wav")) as wav:
        assert wav.getnframes() / wav.getframerate() > 0.5
        assert any(wav.readframes(wav.getnframes()))


def test_hindi_script_uses_the_hindi_voice(monkeypatch):
    names = []

    def load(path):
        names.append(path.name)
        return FakeVoice()

    speak.main(["आपकी meeting कल है।"], load=load)
    speak.main(["Your meeting is tomorrow."], load=load)
    monkeypatch.setenv("PIPER_VOICE_HI", "hi_IN-rohan-medium")
    speak.main(["नमस्ते"], load=load)
    speak.main(["नमस्ते", "--voice", "en_US-joe-medium"], load=load)

    assert names == [
        "hi_IN-priyamvada-medium.onnx",
        "en_US-ryan-medium.onnx",
        "hi_IN-rohan-medium.onnx",
        "en_US-joe-medium.onnx",
    ]


def test_download_with_a_voice_fetches_only_that_one():
    calls = []

    speak.main(["--download", "--voice", "en_US-joe-medium"], download=lambda name, folder: calls.append(name))

    assert calls == ["en_US-joe-medium"]
