import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env when running from the backend folder or repository root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

DATA_DIR = BACKEND_DIR / "data"
AUDIT_LOG_PATH = Path(os.getenv("AUDIT_LOG_PATH", str(DATA_DIR / "audit.jsonl")))
TICKETS_LOG_PATH = Path(os.getenv("TICKETS_LOG_PATH", str(DATA_DIR / "tickets.jsonl")))
ORDERS_DATA_PATH = Path(os.getenv("ORDERS_DATA_PATH", str(DATA_DIR / "orders.json")))
APP_DB_PATH = Path(os.getenv("APP_DB_PATH", str(DATA_DIR / "app.db")))

MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "120"))

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
).strip()
CHROMA_PERSIST_DIRECTORY = Path(
    os.getenv("CHROMA_PERSIST_DIRECTORY", str(DATA_DIR / "chroma"))
)
CHROMA_COLLECTION_NAME = os.getenv(
    "CHROMA_COLLECTION_NAME", "enterprise_documents"
).strip()
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))
# MiniLM cosine similarities for short questions vs long chunks rarely
# exceed ~0.3 even for on-topic matches (measured: 0.11-0.28 for genuine
# matches, <=0.01 for unrelated), so the default sits well below 0.35.
RETRIEVAL_RELEVANCE_THRESHOLD = float(
    os.getenv("RETRIEVAL_RELEVANCE_THRESHOLD", "0.15")
)
MAX_CONVERSATION_HISTORY = int(os.getenv("MAX_CONVERSATION_HISTORY", "10"))
