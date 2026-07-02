from __future__ import annotations

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from .catalog import load_catalog
from .recommender import recommend


app = FastAPI(title="SHL Assessment Recommender", version="1.0.0")


class Message(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)


class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str


class ChatResponse(BaseModel):
    reply: str
    recommendations: list[Recommendation]
    end_of_conversation: bool


@app.get("/health")
def health() -> dict[str, str]:
    load_catalog()
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    messages = [message.model_dump() for message in request.messages]
    result = recommend(messages)
    return ChatResponse(
        reply=result.reply,
        recommendations=result.recommendations,
        end_of_conversation=result.end_of_conversation,
    )
