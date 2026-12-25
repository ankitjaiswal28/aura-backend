"""Send a recording to WS /voice and print what comes back, with timings.

    venv\\Scripts\\python scripts\\voice_client.py <audio file>

Each run is one paid model call.
"""
import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

import websockets

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


async def talk(url, audio):
    async with websockets.connect(url, max_size=None) as ws:
        await ws.send(audio)
        started = time.perf_counter()
        seq = 0
        while True:
            message = await asyncio.wait_for(ws.recv(), timeout=120)
            clock = f"{time.perf_counter() - started:6.1f} s"
            if isinstance(message, bytes):
                SAMPLES.mkdir(exist_ok=True)
                path = SAMPLES / f"reply-{seq}.wav"
                path.write_bytes(message)
                print(clock, "saved", path.name, len(message), "bytes")
                continue
            event = json.loads(message)
            seq = event.get("seq", seq)
            print(clock, message)
            if event["type"] == "done":
                return 0
            # After tts_failed the reply still arrives, so keep listening.
            if event["type"] == "error" and event["code"] != "tts_failed":
                return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("audio", type=Path)
    parser.add_argument("--url", default="ws://localhost:11023/voice")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return asyncio.run(talk(args.url, args.audio.read_bytes()))


if __name__ == "__main__":
    sys.exit(main())
