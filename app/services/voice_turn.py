"""One voice turn: recording in; transcript, reply text and spoken sentences out."""
import asyncio
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import aclosing
from dataclasses import dataclass
from typing import Callable

from .llm.base import LLM, LLMError, Outcome
from .llm.prompt import SYSTEM_PROMPT
from .stt_service import BadAudio

MAX_TURNS = 20
SENTENCE_END = re.compile(r"(?<=[.?!।])\s+|\n+")

# Uvicorn's logger, so the timings show in the server window.
log = logging.getLogger("uvicorn.error")
# Whisper uses every core it is given, so one recording at a time. A thread pool,
# not a lock: a dropped connection cannot stop Whisper, so the next one must wait.
_transcriber = ThreadPoolExecutor(max_workers=1, thread_name_prefix="whisper")


@dataclass
class VoiceServices:
    transcribe: Callable[[bytes], str]
    synthesize: Callable[[str], bytes]
    llm: LLM


def split_sentences(buffer):
    """Return the finished sentences and what is left over."""
    *sentences, rest = SENTENCE_END.split(buffer)
    return [s.strip() for s in sentences if s.strip()], rest


def _error(code, message):
    return {"type": "error", "code": code, "message": message}


async def run_turn(services, history, audio):
    """Yield the JSON messages of one turn; each "audio" message is followed by WAV bytes.

    history is extended only when the turn completes.
    """
    started = time.perf_counter()

    def stage(name):
        log.info("voice %s at %.1f s", name, time.perf_counter() - started)

    yield {"type": "status", "stage": "transcribing"}
    try:
        loop = asyncio.get_running_loop()
        heard = await loop.run_in_executor(_transcriber, services.transcribe, audio)
    except BadAudio as error:
        yield _error("bad_audio", str(error))
        return
    except Exception as error:
        log.error("voice transcription failed: %s", type(error).__name__)
        yield _error("bad_audio", "The recording could not be transcribed.")
        return
    stage("transcribed")
    if not heard:
        yield _error("no_speech", "No speech was heard.")
        return
    yield {"type": "transcript", "text": heard}

    spoken = 0
    voice_failed = False

    async def speak(sentence):
        nonlocal spoken, voice_failed
        if not any(character.isalnum() for character in sentence):
            return
        try:
            wav = await asyncio.to_thread(services.synthesize, sentence)
        except Exception as error:
            log.error("voice output failed: %s", type(error).__name__)
            if not voice_failed:
                voice_failed = True
                yield _error("tts_failed", "The reply could not be spoken.")
            return
        spoken += 1
        if spoken == 1:
            stage("first audio")
        yield {"type": "audio", "seq": spoken}
        yield wav

    question = {"role": "user", "content": heard}
    reply, pending, outcome = "", "", None
    try:
        async with aclosing(services.llm.stream_reply(SYSTEM_PROMPT, [*history, question])) as stream:
            async for item in stream:
                if isinstance(item, Outcome):
                    outcome = item
                    continue
                if not item:
                    continue
                if not reply:
                    stage("first text")
                reply += item
                yield {"type": "reply_delta", "text": item}
                sentences, pending = split_sentences(pending + item)
                for sentence in sentences:
                    async for event in speak(sentence):
                        yield event
    except Exception as error:
        # An LLMError holds only the provider's error name or finish reason, never speech.
        cause = str(error) if isinstance(error, LLMError) else type(error).__name__
        log.error("voice reply failed: %s", cause)
        yield _error("llm_failed", "The model could not answer.")
        return

    if outcome is Outcome.CUT_OFF:
        yield _error("reply_cut_off", "The reply was cut off before it finished.")
        return
    if outcome is Outcome.REFUSED:
        yield _error("reply_refused", "The model declined to answer that.")
        return
    if outcome is not Outcome.COMPLETE or not reply.strip():
        yield _error("llm_failed", "The model sent no reply.")
        return

    async for event in speak(pending.strip()):
        yield event
    history.extend([question, {"role": "assistant", "content": reply}])
    del history[:-2 * MAX_TURNS]
    stage("done")
    yield {"type": "done"}
