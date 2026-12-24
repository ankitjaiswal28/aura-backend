"""Turn text into a WAV file with a local Piper voice.

Usage: venv\\Scripts\\python scripts\\speak.py "text" [--voice NAME] [--out output.wav]
       venv\\Scripts\\python scripts\\speak.py --download

Text with Hindi script uses PIPER_VOICE_HI (hi_IN-priyamvada-medium); other text
uses PIPER_VOICE (en_US-ryan-medium). --voice overrides both.
"""
import argparse
import os
import re
import sys
import wave
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
VOICES_DIR = ROOT / "models" / "piper"
DEFAULT_VOICE = "en_US-ryan-medium"
DEFAULT_HINDI_VOICE = "hi_IN-priyamvada-medium"
DEVANAGARI = re.compile(r"[\u0900-\u097F]")


def load_voice(model_path):
    from piper_tts import PiperVoice

    return PiperVoice.load(model_path)


def download_voice(name, folder):
    from piper_tts.download_voices import download_voice as fetch

    folder.mkdir(parents=True, exist_ok=True)
    fetch(name, folder)


def main(argv=None, load=load_voice, download=download_voice):
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Speak text into a WAV file with local Piper.")
    parser.add_argument("text", nargs="?", help="what to say (put it in quotes)")
    parser.add_argument("--voice", help="Piper voice name (default: chosen from the text)")
    parser.add_argument("--out", default="output.wav", help="WAV file to write")
    parser.add_argument("--download", action="store_true", help="download the voice and exit")
    args = parser.parse_args(argv)
    if not args.download and not (args.text or "").strip():
        parser.error("give some text to speak, or --download")

    # Windows redirects default to cp1252, which cannot print every file name.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    english = os.getenv("PIPER_VOICE") or DEFAULT_VOICE
    hindi = os.getenv("PIPER_VOICE_HI") or DEFAULT_HINDI_VOICE

    if args.download:
        for name in [args.voice] if args.voice else [english, hindi]:
            try:
                download(name, VOICES_DIR)
            except Exception as error:
                print(f"Could not download {name}: {error}", file=sys.stderr)
                return 1
            print(f"Piper voice ready: {name}")
        return 0

    voice_name = args.voice or (hindi if DEVANAGARI.search(args.text) else english)
    model = VOICES_DIR / f"{voice_name}.onnx"
    if not model.is_file() or not Path(f"{model}.json").is_file():
        print(f"Voice not downloaded: {voice_name}. Run speak.py --download --voice {voice_name}", file=sys.stderr)
        return 2

    out = Path(args.out)
    # Write beside the target first, so a failure never leaves half a file.
    partial = out.with_name(out.name + ".part")
    try:
        voice = load(model)
        out.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(partial), "wb") as wav_file:
            voice.synthesize_wav(args.text, wav_file)
        partial.replace(out)
    except Exception as error:
        print(f"Could not speak the text: {error}", file=sys.stderr)
        return 1
    finally:
        partial.unlink(missing_ok=True)

    print(f"Saved: {out.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
