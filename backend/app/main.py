
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from app.schemas.ingestion import IngestionRequest
from app.schemas.assistant import AssistantResult
from app.services.action_router import route_and_execute
from app.services.audit_service import (
    get_recent_audit_events,
    record_audit_event,
    record_failure_event,
)
from app.services.ticket_service import get_recent_tickets
from app.services.llm_service import analyze_message
from app.services.rate_limiter import is_rate_limited
from app.services.response_service import generate_response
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

        # Week 3: Execute allowlisted backend tool if required
        action_result = route_and_execute(result)

        # Week 2: Generate an answer using the detected intent and tool output
        response_markdown = generate_response(result, action_result)

        # Return intent details + tool result + generated answer
        assistant_result = AssistantResult(
            **result.model_dump(),
            action_result=action_result,
            response_markdown=response_markdown,
        )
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

