"""Transcribe an audio file locally with Whisper.

Usage: venv\\Scripts\\python scripts\\transcribe.py <audio file> [--model small]
"""
import argparse
import sys
import time
from pathlib import Path


def load_model(name):
    from faster_whisper import WhisperModel

    return WhisperModel(name, device="cpu", compute_type="int8")


def clock(seconds):
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{secs:02}"


def main(argv=None, load=load_model):
    parser = argparse.ArgumentParser(description="Transcribe an audio file with local Whisper.")
    parser.add_argument("audio", help="audio file (wav, mp3, m4a, ...)")
    parser.add_argument("--model", default="small", help="Whisper model size (default: small)")
    args = parser.parse_args(argv)

    # Windows redirects default to cp1252, which cannot print Hindi.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    if not Path(args.audio).is_file():
        print(f"File not found: {args.audio}", file=sys.stderr)
        return 2

    model = load(args.model)
    started = time.perf_counter()
    lines = []
    try:
        segments, info = model.transcribe(args.audio, vad_filter=True)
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
