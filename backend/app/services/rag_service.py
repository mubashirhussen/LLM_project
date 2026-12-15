from pathlib import Path
import re

from app.config import DATA_DIR

KB_DIR = DATA_DIR / "kb"
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


def _load_chunks(kb_dir: Path) -> list[dict[str, str]]:
    if not kb_dir.exists():
        return []
    chunks: list[dict[str, str]] = []
    for path in sorted(kb_dir.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        sections = re.split(r"(?m)^##\s+", content)
        for idx, section in enumerate(sections):
            text = section.strip()
            if not text:
                continue
            lines = text.splitlines()
            title = lines[0].lstrip("# ").strip()
            body = "\n".join(lines[1:]).strip() or title
            chunks.append(
                {
                    "doc_id": f"{path.stem}#{idx}",
                    "title": title,
                    "snippet": body,
                }
            )
    return chunks


def retrieve_kb_context(
    query: str,
    top_k: int = 2,
    kb_dir: Path = KB_DIR,
) -> list[dict[str, str]]:
    """Retrieve top-k relevant knowledge base chunks for a validated query."""
    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    scored: list[tuple[float, dict[str, str]]] = []
    for chunk in _load_chunks(kb_dir):
        chunk_tokens = _tokenize(f"{chunk['title']} {chunk['snippet']}")
        overlap = len(query_tokens & chunk_tokens)
        if overlap == 0:
            continue
        score = overlap / (len(query_tokens) ** 0.5)
        scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in scored[:top_k]]


def retrieve_rag_context(
    query: str,
    top_k: int = 5,
) -> list[dict[str, str]]:
    """Retrieve relevant chunks from ChromaDB (uploaded docs) and static KB."""
    if not query or not query.strip():
        return []

    results: list[dict[str, str]] = []
    seen_ids: set[str] = set()

    # 1. Semantic retrieval from uploaded documents in ChromaDB
    try:
        from app.services.vector_store import search_chunks

        for item in search_chunks(query=query, top_k=top_k):
            cid = item.get("chunk_id", "")
            if cid and cid not in seen_ids:
                seen_ids.add(cid)
                results.append(
                    {
                        "doc_id": cid,
                        "document_id": item.get("document_id", ""),
                        "filename": item.get("filename", ""),
                        "page_number": str(item.get("page_number") or ""),
                        "title": item.get("filename", "Uploaded Document"),
                        "snippet": item.get("chunk_text", ""),
                    }
                )
    except Exception:
        # Gracefully fall back to static KB if vector store/embedding is unavailable
        pass

    # 2. Static knowledge base fallback/supplement
    for kb_item in retrieve_kb_context(query=query, top_k=2):
        did = kb_item["doc_id"]
        if did not in seen_ids:
            seen_ids.add(did)
            results.append(kb_item)

    return results[:top_k]
