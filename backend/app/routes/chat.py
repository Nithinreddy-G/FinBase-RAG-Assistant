"""
Chat API route: ties together retrieval, grounded generation, citations
and conversation memory behind POST /api/chat.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.schemas.chat_schema import ChatRequest, ChatResponse, ResetRequest, SourceReference
from app.services.llm_service import (
    conversation_store,
    build_sources,
    generate_answer,
    resolve_followup,
)
from app.services.retriever import retrieve

logger = logging.getLogger("finbase.chat")
router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question must not be empty.")

    conversation_id = request.conversation_id or "default"
    history = conversation_store.get_history(conversation_id)

    try:
        standalone_question = resolve_followup(question, history)
    except Exception:  # noqa: BLE001
        # Follow-up resolution is a best-effort convenience; never let it
        # block the request.
        standalone_question = question

    try:
        chunks = retrieve(standalone_question)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Retrieval failed")
        raise HTTPException(
            status_code=503,
            detail=f"The knowledge base is currently unavailable: {exc}",
        ) from exc

    try:
        answer = generate_answer(question, chunks, history=history)
    except RuntimeError as exc:
        # Missing/misconfigured LLM API key.
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("LLM generation failed")
        raise HTTPException(
            status_code=502,
            detail=f"The assistant could not generate an answer right now: {exc}",
        ) from exc

    sources = build_sources(chunks) if chunks else []
    grounded = len(sources) > 0

    conversation_store.append(conversation_id, question, answer)

    return ChatResponse(
        answer=answer,
        sources=[SourceReference(**s) for s in sources],
        grounded=grounded,
        conversation_id=conversation_id,
    )


@router.post("/chat/reset")
def reset_conversation(request: ResetRequest) -> dict:
    conversation_store.reset(request.conversation_id or "default")
    return {"status": "ok", "conversation_id": request.conversation_id}
