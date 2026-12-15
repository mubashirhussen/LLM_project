from datetime import datetime, timezone
import io
from pathlib import Path
import sqlite3
import uuid

import docx
import fitz  # PyMuPDF

from app.config import APP_DB_PATH, MAX_UPLOAD_SIZE_MB
from app.schemas.documents import DocumentMetadata
from app.services.chunking_service import chunk_pages


class UnsupportedMediaTypeError(ValueError):
    """Raised when an uploaded file has an unsupported extension."""


def _get_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            document_id TEXT PRIMARY KEY,
            original_filename TEXT NOT NULL,
            file_type TEXT NOT NULL,
            upload_timestamp TEXT NOT NULL,
            total_pages INTEGER NOT NULL,
            total_chunks INTEGER NOT NULL,
            processing_status TEXT NOT NULL
        )
        """
    )
    return conn


def extract_pdf_pages(content: bytes) -> list[tuple[int | None, str]]:
    if not content.startswith(b"%PDF"):
        raise ValueError("Invalid PDF file content.")
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise ValueError("Corrupted or unreadable PDF file.") from exc

    pages: list[tuple[int | None, str]] = []
    for idx, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        if text:
            pages.append((idx, text))
    doc.close()
    if not pages:
        raise ValueError("PDF document contains no extractable text.")
    return pages


def extract_docx_pages(content: bytes) -> list[tuple[int | None, str]]:
    if not content.startswith(b"PK"):
        raise ValueError("Invalid DOCX file content.")
    try:
        document = docx.Document(io.BytesIO(content))
    except Exception as exc:
        raise ValueError("Corrupted or unreadable DOCX file.") from exc

    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    if not paragraphs:
        raise ValueError("DOCX document contains no extractable text.")
    return [(1, "\n".join(paragraphs))]


def process_uploaded_document(
    filename: str,
    content: bytes,
    db_path: Path = APP_DB_PATH,
) -> tuple[DocumentMetadata, list[dict]]:
    """Validate, extract, chunk, and persist metadata for an uploaded PDF/DOCX."""
    safe_name = Path(filename or "").name
    ext = Path(safe_name).suffix.lower()
    if ext not in {".pdf", ".docx"}:
        raise UnsupportedMediaTypeError(
            "Unsupported file type. Only .pdf and .docx are allowed."
        )

    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if not content:
        raise ValueError("Uploaded file is empty.")
    if len(content) > max_bytes:
        raise ValueError(f"File exceeds maximum size of {MAX_UPLOAD_SIZE_MB} MB.")

    file_type = ext.lstrip(".")
    pages = (
        extract_pdf_pages(content)
        if file_type == "pdf"
        else extract_docx_pages(content)
    )

    document_id = f"doc_{uuid.uuid4().hex[:10]}"
    chunks = chunk_pages(document_id, pages)
    if not chunks:
        raise ValueError("Document produced no valid text chunks.")

    metadata = DocumentMetadata(
        document_id=document_id,
        original_filename=safe_name,
        file_type=file_type,  # type: ignore[arg-type]
        upload_timestamp=datetime.now(timezone.utc).isoformat(),
        total_pages=len(pages),
        total_chunks=len(chunks),
        processing_status="processed",
    )

    with _get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO documents (
                document_id, original_filename, file_type,
                upload_timestamp, total_pages, total_chunks, processing_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                metadata.document_id,
                metadata.original_filename,
                metadata.file_type,
                metadata.upload_timestamp,
                metadata.total_pages,
                metadata.total_chunks,
                metadata.processing_status,
            ),
        )
        conn.commit()

    return metadata, chunks


def list_documents(db_path: Path = APP_DB_PATH) -> list[DocumentMetadata]:
    """Return all uploaded document metadata records (newest first)."""
    if not db_path.exists():
        return []
    with _get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT document_id, original_filename, file_type,
                   upload_timestamp, total_pages, total_chunks, processing_status
            FROM documents
            ORDER BY upload_timestamp DESC
            """
        ).fetchall()
    return [
        DocumentMetadata(
            document_id=r[0],
            original_filename=r[1],
            file_type=r[2],
            upload_timestamp=r[3],
            total_pages=r[4],
            total_chunks=r[5],
            processing_status=r[6],
        )
        for r in rows
    ]


def get_document(
    document_id: str,
    db_path: Path = APP_DB_PATH,
) -> DocumentMetadata | None:
    """Return metadata for a single document, or None if not found."""
    if not db_path.exists():
        return None
    with _get_conn(db_path) as conn:
        row = conn.execute(
            """
            SELECT document_id, original_filename, file_type,
                   upload_timestamp, total_pages, total_chunks, processing_status
            FROM documents
            WHERE document_id = ?
            """,
            (document_id,),
        ).fetchone()
    if not row:
        return None
    return DocumentMetadata(
        document_id=row[0],
        original_filename=row[1],
        file_type=row[2],
        upload_timestamp=row[3],
        total_pages=row[4],
        total_chunks=row[5],
        processing_status=row[6],
    )


def delete_document(
    document_id: str,
    db_path: Path = APP_DB_PATH,
) -> bool:
    """Delete a document metadata record. Returns True if deleted, False if not found."""
    if not db_path.exists():
        return False
    with _get_conn(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM documents WHERE document_id = ?",
            (document_id,),
        )
        conn.commit()
        return cursor.rowcount > 0
