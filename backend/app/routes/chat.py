import logging
import uuid

from fastapi import APIRouter, HTTPException

from ..schemas.chat_schema import ChatRequest, ChatResponse, SourceReference
from ..services.conversation_memory import get_memory
from ..services.retriever import retrieve, has_sufficient_context
from ..services.llm_service import get_llm_service
from ..services.vector_store import get_vector_store
from ..config import get_settings

router = APIRouter(prefix="/api/chat", tags=["chat"])
logger = logging.getLogger("finbase.chat")


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest):
    settings = get_settings()
    memory = get_memory()
    conversation_id = request.conversation_id or ""
    if not conversation_id:
        conversation_id = str(uuid.uuid4())

    standalone_question = memory.reformulate_query(conversation_id, request.question)

    store = get_vector_store(settings.chroma_db_path)
    try:
        retrieved = retrieve(
            standalone_question,
            store,
            top_k=settings.top_k,
            relevance_threshold=settings.relevance_threshold,
            min_relevance_threshold=settings.min_relevance_threshold,
        )
    except Exception as exc:
        logger.exception("retrieval failed for question=%r", standalone_question)
        raise HTTPException(status_code=503, detail="The knowledge base is temporarily unavailable.") from exc

    logger.info("question=%r rewritten=%r sources=%d", request.question, standalone_question, len(retrieved))

    llm = get_llm_service(settings.gemini_api_key, settings.llm_model)
    result = llm.generate_answer(request.question, retrieved)

    memory.add_message(conversation_id, "user", request.question)
    memory.add_message(conversation_id, "assistant", result["answer"])

    sources = [
        SourceReference(
            document=c["document_name"],
            section=c.get("section_heading", "General"),
            page=c.get("page_number", 0),
        )
        for c in retrieved
    ]

    return ChatResponse(
        answer=result["answer"],
        conversation_id=conversation_id,
        sources=sources,
        grounded=result["grounded"] and has_sufficient_context(retrieved),
    )


@router.delete("/{conversation_id}")
def reset_conversation(conversation_id: str):
    deleted = get_memory().reset(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"message": "Conversation reset", "conversation_id": conversation_id}
