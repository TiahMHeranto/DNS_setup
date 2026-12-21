"""Main FastAPI application entry point for the chatbot backend."""

import os
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DEFAULT_ORIGINS: str = "http://localhost:8060,http://localhost:3000"


def _get_allowed_origins() -> list[str]:
    """Parse allowed CORS origins from the environment."""
    raw_origins = os.getenv("ALLOWED_ORIGINS", DEFAULT_ORIGINS)
    return [
        origin.strip()
        for origin in raw_origins.split(",")
        if origin.strip()
    ]


app = FastAPI(
    title="Chatbot API",
    description="Backend API for the Next.js chatbot application.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    """Schema for the health check response."""

    status: Literal["ok"] = "ok"


class ChatMessage(BaseModel):
    """Schema representing a single message in a conversation."""

    role: Literal["user", "assistant", "system"]
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    """Schema for an incoming chat request from the frontend."""

    message: str = Field(..., min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """Schema for the chatbot reply returned to the frontend."""

    reply: str


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    """Verify that the backend service is running."""
    return HealthResponse(status="ok")


@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    """Process a user message and return an assistant response.

    Args:
        payload: Incoming user message and optional conversation history.

    Returns:
        A structured reply from the chatbot.
    """
    # Remplacez cette logique par l'appel à votre LLM (OpenAI, Gemini, Ollama...)
    reply_text = f"Écho du backend : {payload.message}"
    return ChatResponse(reply=reply_text)