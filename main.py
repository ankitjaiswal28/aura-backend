"""
Jarvis Backend — entrypoint
Run with: uvicorn main:app --reload --port 11023
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()  # loads variables from .env into the environment

app = FastAPI(
    title="Jarvis Backend",
    description="Central API for the Jarvis personal AI assistant",
    version="0.1.0",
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


@app.get("/health")
def health_check():
    """Basic liveness check — confirms the server is up and responding."""
    return {"status": "ok", "service": "jarvis-backend"}


@app.get("/")
def root():
    return {"message": "Jarvis backend is running. See /health and /docs."}
