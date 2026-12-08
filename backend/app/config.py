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
