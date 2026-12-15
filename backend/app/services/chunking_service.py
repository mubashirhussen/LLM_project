from typing import Any

import tiktoken

from app.config import CHUNK_OVERLAP, CHUNK_SIZE

_ENCODING = tiktoken.get_encoding("cl100k_base")


def _count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))


def chunk_pages(
    document_id: str,
    pages: list[tuple[int | None, str]],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    """Split extracted page texts into token-bounded, overlapping chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and < chunk_size.")

    chunks: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    chunk_index = 0

    for page_number, page_text in pages:
        paragraphs = [p.strip() for p in page_text.splitlines() if p.strip()]
        if not paragraphs:
            continue

        current_paras: list[str] = []
        current_tokens = 0

        for para in paragraphs:
            para_tokens = _count_tokens(para)
            if current_paras and current_tokens + para_tokens > chunk_size:
                chunk_text = "\n".join(current_paras).strip()
                if chunk_text and chunk_text not in seen_texts:
                    seen_texts.add(chunk_text)
                    chunks.append(
                        {
                            "document_id": document_id,
                            "chunk_id": f"{document_id}_chunk_{chunk_index:03d}",
                            "page_number": page_number,
                            "chunk_index": chunk_index,
                            "text": chunk_text,
                        }
                    )
                    chunk_index += 1

                # Keep trailing paragraphs that fit within chunk_overlap.
                overlap_paras: list[str] = []
                overlap_tokens = 0
                for prev in reversed(current_paras):
                    t = _count_tokens(prev)
                    if overlap_tokens + t <= chunk_overlap:
                        overlap_paras.insert(0, prev)
                        overlap_tokens += t
                    else:
                        break
                current_paras = overlap_paras
                current_tokens = overlap_tokens

            current_paras.append(para)
            current_tokens += para_tokens

        if current_paras:
            chunk_text = "\n".join(current_paras).strip()
            if chunk_text and chunk_text not in seen_texts:
                seen_texts.add(chunk_text)
                chunks.append(
                    {
                        "document_id": document_id,
                        "chunk_id": f"{document_id}_chunk_{chunk_index:03d}",
                        "page_number": page_number,
                        "chunk_index": chunk_index,
                        "text": chunk_text,
                    }
                )
                chunk_index += 1

    return chunks
