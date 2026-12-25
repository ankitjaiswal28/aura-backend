"""What every model provider offers the rest of the backend."""
from enum import Enum
from typing import AsyncIterator, Protocol

# Enough for a spoken reply plus any thinking the model does first.
MAX_TOKENS = 4000
TIMEOUT_SECONDS = 60


class Outcome(Enum):
    COMPLETE = "complete"
    CUT_OFF = "cut_off"
    REFUSED = "refused"


class LLMError(Exception):
    """The provider could not produce a reply."""


class LLM(Protocol):
    def stream_reply(self, system: str, messages: list[dict]) -> AsyncIterator["str | Outcome"]:
        """Yield text pieces, then exactly one Outcome. Raise LLMError on failure.

        messages: [{"role": "user" | "assistant", "content": str}]
        """
