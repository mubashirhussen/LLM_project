
import json

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import ValidationError

from app.schemas.conversations import ConversationDetail, ConversationSummary
from app.schemas.documents import DocumentMetadata, DocumentUploadResponse
from app.schemas.ingestion import IngestionRequest
from app.schemas.assistant import AssistantResult
from app.services.agent_loop import run_agent_loop
from app.services.audit_service import (
    get_recent_audit_events,
    record_audit_event,
    record_failure_event,
)
from app.services.document_service import (
    UnsupportedMediaTypeError,
    delete_document,
    get_document,
    list_documents,
    process_uploaded_document,
)
from app.services.vector_store import delete_document_vectors, index_document_chunks
from app.services.ticket_service import get_recent_tickets
from app.services.llm_service import analyze_message
from app.services.rate_limiter import is_rate_limited
from app.services.response_service import generate_response
from app.services.session_service import (
    delete_conversation,
    get_conversation,
    list_conversations,
    record_session_turn,
    save_turn,
)
from app.utils.token_counter import estimate_tokens
from app.utils.logger import get_logger

log = get_logger(__name__)

# Instructor raises this when all retries are exhausted.
try:
    from instructor.exceptions import InstructorRetryException
except ImportError:
    try:
        from instructor.core.exceptions import InstructorRetryException
    except ImportError:
        # Fallback: if neither path exists, alias to a type that is
        # never raised so the except clause is simply skipped.
        InstructorRetryException = type("_Unreachable", (Exception,), {})

app = FastAPI(
    title="Enterprise Structured Ingestion Firewall",
    description="Classifies user messages and validates structured AI output.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "Ingestion Firewall API is running"
    }


@app.get("/api/history")
def get_history(limit: int = 20):
    bounded_limit = max(1, min(limit, 100))
    return {"items": get_recent_audit_events(limit=bounded_limit)}


@app.get("/api/tickets")
def get_tickets(limit: int = 20):
    bounded_limit = max(1, min(limit, 100))
    return {"items": get_recent_tickets(limit=bounded_limit)}


@app.post("/api/analyze/stream")
def analyze_stream(request: IngestionRequest, http_request: Request):
    client_ip = http_request.client.host if http_request.client else "unknown"
    if is_rate_limited(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait a minute before trying again.",
        )

    def _event_stream():
        yield f"data: {json.dumps({'stage': 'classify'})}\n\n"
        result = analyze_message(request.message)
        result.token_metadata.estimated_input_tokens = estimate_tokens(request.message)

        yield f"data: {json.dumps({'stage': 'action', 'intent': result.intent})}\n\n"
        action_result, kb_context = run_agent_loop(result)

        yield f"data: {json.dumps({'stage': 'generate'})}\n\n"
        response_markdown = generate_response(result, action_result, kb_context)

        sources = [
            {
                "document_id": item["document_id"],
                "filename": item.get("filename", ""),
                "page_number": int(item["page_number"]) if str(item.get("page_number", "")).isdigit() else None,
                "chunk_id": item["doc_id"],
            }
            for item in kb_context
            if item.get("document_id")
        ]

        session_id = http_request.headers.get("X-Session-Id", "").strip()
        assistant_result = AssistantResult(
            **result.model_dump(),
            session_id=session_id or None,
            action_result=action_result,
            sources=sources,
            response_markdown=response_markdown,
        )
        retrieval_status = "grounded" if kb_context else "none"
        saved_sid = save_turn(
            session_id=session_id,
            user_message=request.message,
            assistant_result=assistant_result,
            retrieval_status=retrieval_status,
        )
        assistant_result.session_id = saved_sid
        record_audit_event(request.message, assistant_result)
        yield f"data: {json.dumps({'stage': 'done', 'result': assistant_result.model_dump()})}\n\n"

    return StreamingResponse(_event_stream(), media_type="text/event-stream")


@app.post("/api/analyze", response_model=AssistantResult)
def analyze(request: IngestionRequest, http_request: Request):
    client_ip = http_request.client.host if http_request.client else "unknown"
    if is_rate_limited(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait a minute before trying again.",
        )
    # The Pydantic validator already strips whitespace; no need for
    # a second .strip() call here.
    message = request.message

    if not message:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty."
        )

    try:
        log.info("Incoming message (%d chars)", len(message))

        # Week 1: Detect user intent
        result = analyze_message(message)

        result.token_metadata.estimated_input_tokens = (
            estimate_tokens(message)
        )

        # Phase B: Bounded deterministic agent loop (action routing + verification + RAG)
        action_result, kb_context = run_agent_loop(result)

        # Week 2: Generate an answer using the detected intent, tool output, and KB context
        response_markdown = generate_response(result, action_result, kb_context)

        sources = [
            {
                "document_id": item["document_id"],
                "filename": item.get("filename", ""),
                "page_number": int(item["page_number"]) if str(item.get("page_number", "")).isdigit() else None,
                "chunk_id": item["doc_id"],
            }
            for item in kb_context
            if item.get("document_id")
        ]

        # Return intent details + tool result + sources + generated answer
        session_id = http_request.headers.get("X-Session-Id", "").strip()
        assistant_result = AssistantResult(
            **result.model_dump(),
            session_id=session_id or None,
            action_result=action_result,
            sources=sources,
            response_markdown=response_markdown,
        )
        retrieval_status = "grounded" if kb_context else "none"
        saved_sid = save_turn(
            session_id=session_id,
            user_message=message,
            assistant_result=assistant_result,
            retrieval_status=retrieval_status,
        )
        assistant_result.session_id = saved_sid
        record_audit_event(message, assistant_result)
        return assistant_result

    except ValidationError as exc:
        log.warning("Schema validation failed: %s", exc.errors())
        record_failure_event(message, "ValidationError")
        raise HTTPException(
            status_code=502,
            detail={
                "error": "The model response did not pass schema validation.",
                "validation_errors": exc.errors(),
            },
        ) from exc

    except InstructorRetryException as exc:
        log.error("Instructor exhausted retries: %s", exc)
        record_failure_event(message, "InstructorRetryException")
        raise HTTPException(
            status_code=502,
            detail={
                "error": (
                    "The LLM failed to produce a valid response after "
                    "multiple retries."
                ),
                "details": str(exc),
            },
        ) from exc

    except Exception as exc:
        log.error("Unhandled LLM error: %s", exc, exc_info=True)
        record_failure_event(message, type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail=(
                "LLM request failed. Check the API key, model name, "
                "network, and provider limits."
            ),
        ) from exc



@app.post("/api/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    content = await file.read()
    try:
        metadata, chunks = process_uploaded_document(
            filename=file.filename or "",
            content=content,
        )
        index_document_chunks(
            document_id=metadata.document_id,
            filename=metadata.original_filename,
            chunks=chunks,
        )
    except UnsupportedMediaTypeError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return DocumentUploadResponse(
        document_id=metadata.document_id,
        filename=metadata.original_filename,
        status=metadata.processing_status,
        total_pages=metadata.total_pages,
        total_chunks=metadata.total_chunks,
        message="Document uploaded and indexed successfully.",
    )


@app.get("/api/documents", response_model=list[DocumentMetadata])
def get_documents():
    return list_documents()


@app.get("/api/documents/{document_id}", response_model=DocumentMetadata)
def get_document_by_id(document_id: str):
    doc = get_document(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@app.delete("/api/documents/{document_id}")
def remove_document(document_id: str):
    deleted = delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    try:
        delete_document_vectors(document_id)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Document metadata deleted, but vector cleanup failed.",
        ) from exc
    return {"status": "deleted", "document_id": document_id}


@app.get("/api/conversations", response_model=list[ConversationSummary])
def get_conversations(limit: int = 20):
    bounded_limit = max(1, min(limit, 100))
    return list_conversations(limit=bounded_limit)


@app.get("/api/conversations/{session_id}", response_model=ConversationDetail)
def get_conversation_by_id(session_id: str):
    conv = get_conversation(session_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conv


@app.delete("/api/conversations/{session_id}")
def remove_conversation(session_id: str):
    deleted = delete_conversation(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"status": "deleted", "session_id": session_id}
