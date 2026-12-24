"""Transcribe an audio file locally with Whisper.

Usage: venv\\Scripts\\python scripts\\transcribe.py <audio file> [--model small]
       venv\\Scripts\\python scripts\\transcribe.py --download

The default model is WHISPER_MODEL from .env, or large-v3-turbo.
WHISPER_LANGUAGE is hi (Hindi mixed with English) unless set; auto detects it.
"""
import argparse
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_MODEL = "large-v3-turbo"
# Shows Whisper the style to write: Hindi in Devanagari, English words in Latin letters.
MIXED_PROMPT = "यह Hindi और English mixed बातचीत है। Kal मेरी meeting है, please reminder set कर दो।"


def load_model(name):
    from faster_whisper import WhisperModel

    return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=min(8, os.cpu_count() or 4))


def speech_options():
    # beam_size 1 was about as accurate as the default 5 on our recordings, and faster.
    options = {"vad_filter": True, "beam_size": 1}
    language = os.getenv("WHISPER_LANGUAGE") or "hi"
    if language != "auto":
        options["language"] = language
    if language == "hi":
        options["initial_prompt"] = MIXED_PROMPT
    return options


def clock(seconds):
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{secs:02}"


def main(argv=None, load=load_model):
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    parser = argparse.ArgumentParser(description="Transcribe an audio file with local Whisper.")
    parser.add_argument("audio", nargs="?", help="audio file (wav, mp3, m4a, ...)")
    parser.add_argument("--model", default=os.getenv("WHISPER_MODEL") or DEFAULT_MODEL, help="Whisper model size")
    parser.add_argument("--download", action="store_true", help="download the model and exit")
    args = parser.parse_args(argv)
    if not args.audio and not args.download:
        parser.error("give an audio file, or --download")

    # Windows redirects default to cp1252, which cannot print Hindi.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    if args.download:
        load(args.model)
        print(f"Whisper model ready: {args.model}")
        return 0

    if not Path(args.audio).is_file():
        print(f"File not found: {args.audio}", file=sys.stderr)
        return 2

    model = load(args.model)
    started = time.perf_counter()
    lines = []
    try:
        segments, info = model.transcribe(args.audio, **speech_options())
        for segment in segments:  # lazy: each line is transcribed as we reach it
            text = segment.text.strip()
            lines.append(text)
            print(f"[{clock(segment.start)} -> {clock(segment.end)}] {text}", flush=True)
    except Exception as error:
        print(f"Could not transcribe {args.audio}: {error}", file=sys.stderr)
        return 1
    elapsed = time.perf_counter() - started

    if not lines:
        print("No speech detected.")
        return 0

    print(f"\nLanguage: {info.language} ({info.language_probability:.0%})")
    print(f"Audio: {info.duration:.1f} s, transcribed in {elapsed:.1f} s")
    print(f"Text: {' '.join(lines)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
