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
