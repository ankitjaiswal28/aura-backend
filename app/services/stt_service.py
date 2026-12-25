"""Speech to text with local Whisper."""
import io
import os

DEFAULT_MODEL = "large-v3-turbo"
# Shows Whisper the style to write: Hindi in Devanagari, English words in Latin letters.
MIXED_PROMPT = "यह Hindi और English mixed बातचीत है। Kal मेरी meeting है, please reminder set कर दो।"

SAMPLE_RATE = 16000
MAX_SECONDS = 60
MAX_BYTES = 5 * 1024 * 1024


class BadAudio(Exception):
    """The recording is too long, too large or unreadable."""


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


def _check_length(audio):
    """Stop decoding at the limit: a small file can hold hours of sound."""
    import av

    seconds = 0.0
    with av.open(io.BytesIO(audio), mode="r", metadata_errors="ignore") as container:
        for frame in container.decode(audio=0):
            seconds += frame.samples / frame.sample_rate
            if seconds > MAX_SECONDS + 1:
                raise BadAudio("The recording is too long.")


def transcribe_bytes(model, audio):
    """Return what was said in the recording, or "" when there is no speech."""
    from faster_whisper.audio import decode_audio

    if len(audio) > MAX_BYTES:
        raise BadAudio("The recording is too large.")
    try:
        _check_length(audio)
        samples = decode_audio(io.BytesIO(audio), sampling_rate=SAMPLE_RATE)
    except BadAudio:
        raise
    except Exception as error:
        raise BadAudio("The recording could not be read.") from error
    if len(samples) == 0:
        raise BadAudio("The recording is empty.")
    if len(samples) > MAX_SECONDS * SAMPLE_RATE:
        raise BadAudio("The recording is too long.")
    segments, _info = model.transcribe(samples, **speech_options())
    return " ".join(segment.text.strip() for segment in segments).strip()
