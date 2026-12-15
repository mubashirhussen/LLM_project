def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def precision_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be positive.")
    top_k = _dedupe_preserve_order(retrieved_ids)[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for cid in top_k if cid in relevant_ids)
    return hits / k


def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be positive.")
    if not relevant_ids:
        return 1.0 if not retrieved_ids else 0.0
    top_k = _dedupe_preserve_order(retrieved_ids)[:k]
    hits = sum(1 for cid in top_k if cid in relevant_ids)
    return hits / len(relevant_ids)


def reciprocal_rank(retrieved_ids: list[str], relevant_ids: set[str]) -> float:
    if not relevant_ids:
        return 0.0
    for idx, cid in enumerate(_dedupe_preserve_order(retrieved_ids), start=1):
        if cid in relevant_ids:
            return 1.0 / idx
    return 0.0


def hit_rate_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be positive.")
    if not relevant_ids:
        return 1.0 if not retrieved_ids else 0.0
    top_k = _dedupe_preserve_order(retrieved_ids)[:k]
    return 1.0 if any(cid in relevant_ids for cid in top_k) else 0.0
