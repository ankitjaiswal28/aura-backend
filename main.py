"""
AURA Backend — entrypoint
Run with: uvicorn main:app --reload --port 11023
"""

import os
from contextlib import asynccontextmanager
from functools import partial

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.routes.voice import router as voice_router
from app.services import stt_service
from app.services.llm import create_llm
from app.services.tts_service import Speaker
from app.services.voice_turn import VoiceServices

load_dotenv()  # loads variables from .env into the environment


@asynccontextmanager
async def lifespan(app):
    # The model settings first, so a wrong one stops startup before Whisper loads.
    llm = create_llm(os.environ)
    whisper = stt_service.load_model(os.getenv("WHISPER_MODEL") or stt_service.DEFAULT_MODEL)
    app.state.voice = VoiceServices(
        transcribe=partial(stt_service.transcribe_bytes, whisper),
        synthesize=Speaker().synthesize,
        llm=llm,
    )
    yield


app = FastAPI(
    title="AURA Backend",
    description="Central API for the AURA personal AI assistant",
    version="0.2.0",
    lifespan=lifespan,
)

# CORS: lets the web dashboard (browser) call this API. Origins come from
# CORS_ORIGINS in .env (comma-separated); defaults to the local Next.js dev server.
_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(voice_router)


@app.get("/health")
def health_check():
    """Basic liveness check — confirms the server is up and responding."""
    return {"status": "ok", "service": "aura-backend"}


@app.get("/")
def root():
    return {"message": "AURA backend is running. See /health and /docs."}
