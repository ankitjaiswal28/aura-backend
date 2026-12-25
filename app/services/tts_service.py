"""Text to speech with local Piper voices."""
import io
import os
import re
import wave
from pathlib import Path

VOICES_DIR = Path(__file__).resolve().parent.parent.parent / "models" / "piper"
DEFAULT_VOICE = "en_US-ryan-medium"
# CC BY-NC-SA 4.0: non-commercial use only.
DEFAULT_HINDI_VOICE = "hi_IN-pratham-medium"
DEVANAGARI = re.compile(r"[\u0900-\u097F]")


def load_voice(model_path):
    from piper_tts import PiperVoice

    return PiperVoice.load(model_path)


def voice_for(text):
    """Hindi script gets the Hindi voice, anything else the English one."""
    if DEVANAGARI.search(text):
        return os.getenv("PIPER_VOICE_HI") or DEFAULT_HINDI_VOICE
    return os.getenv("PIPER_VOICE") or DEFAULT_VOICE


class Speaker:
    def __init__(self, load=load_voice, voices_dir=VOICES_DIR):
        self._load = load
        self._voices_dir = Path(voices_dir)
        self._voices = {}

    def synthesize(self, text):
        """Return the text spoken as WAV bytes."""
        name = voice_for(text)
        if name not in self._voices:
            self._voices[name] = self._load(self._voices_dir / f"{name}.onnx")
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            self._voices[name].synthesize_wav(text, wav_file)
        return buffer.getvalue()
