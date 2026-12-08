"""Shared Groq client instances.

Creating a new ``Groq`` object on every request is wasteful — it re-
negotiates connections and re-initialises internal state each time.
This module exposes **module-level singletons** so the rest of the
application can simply ``from app.services.groq_client import …``.

Two clients are provided:

* ``groq_client`` – plain Groq SDK client (for free-form completions).
* ``instructor_client`` – Instructor-wrapped client (for structured output).
"""

import instructor
from groq import Groq

from app.config import GROQ_API_KEY
from app.utils.logger import get_logger

log = get_logger(__name__)


def _build_clients() -> tuple[Groq, instructor.Instructor]:
    """Build the shared clients once at import time.

    If ``GROQ_API_KEY`` is empty the clients are still created (with a
    blank key) so that import never fails.  Each service function must
    still guard against a missing key before making an LLM call.
    """
    if not GROQ_API_KEY:
        log.warning(
            "GROQ_API_KEY is not set — LLM calls will fail until "
            "it is added to backend/.env"
        )

    raw = Groq(api_key=GROQ_API_KEY)
    structured = instructor.from_groq(raw, mode=instructor.Mode.JSON)

    log.info("Groq clients initialised (model calls will use the key from .env)")
    return raw, structured


groq_client, instructor_client = _build_clients()
