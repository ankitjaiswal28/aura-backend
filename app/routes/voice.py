"""WS /voice: one connection is one conversation, one turn at a time."""
import asyncio
import os
from contextlib import aclosing

import anyio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.voice_turn import run_turn

router = APIRouter()
# What the React Native app on the emulator sends, and local tools.
DEFAULT_ORIGINS = "http://10.0.2.2:11023,http://localhost:11023"
# The app sends one recording and waits; each queued one costs a model call.
MAX_WAITING = 2


def _origin_allowed(origin):
    # Only browsers and React Native send Origin. CORS does not cover WebSockets,
    # so without this any web page could open one and spend API credit.
    allowed = os.getenv("VOICE_ORIGINS") or DEFAULT_ORIGINS
    return origin is None or origin in [item.strip() for item in allowed.split(",")]


async def _receive(websocket, inbox):
    """Collect messages until the phone disconnects or sends too many."""
    while True:
        message = await websocket.receive()
        if message["type"] == "websocket.disconnect":
            return
        if inbox.full():
            await websocket.close(code=1008)
            return
        inbox.put_nowait(message)


async def _answer(websocket, inbox):
    services = websocket.app.state.voice
    history = []
    while True:
        audio = (await inbox.get()).get("bytes")
        if audio is None:
            await websocket.send_json(
                {"type": "error", "code": "bad_audio", "message": "Send the recording as audio."})
            continue
        async with aclosing(run_turn(services, history, audio)) as events:
            async for event in events:
                if isinstance(event, bytes):
                    await websocket.send_bytes(event)
                else:
                    await websocket.send_json(event)


@router.websocket("/voice")
async def voice(websocket: WebSocket):
    if not _origin_allowed(websocket.headers.get("origin")):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    inbox = asyncio.Queue(maxsize=MAX_WAITING)
    # A disconnect cancels the turn, which closes the model's stream. anyio's task
    # group, so cancelling the connection itself unwinds cleanly too.
    async with anyio.create_task_group() as tasks:
        async def receive():
            await _receive(websocket, inbox)
            tasks.cancel_scope.cancel()

        async def answer():
            try:
                await _answer(websocket, inbox)
            except (WebSocketDisconnect, OSError):
                # Sending to a phone that has gone is normal.
                tasks.cancel_scope.cancel()

        tasks.start_soon(receive)
        tasks.start_soon(answer)
