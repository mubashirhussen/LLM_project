import re

_CITATION_RE = re.compile(r"\[([a-zA-Z0-9_#-]+)\]")


def score_answer_relevance(question: str, answer: str) -> float:
    q_words = set(re.findall(r"[a-z0-9]+", question.lower()))
    a_words = set(re.findall(r"[a-z0-9]+", answer.lower()))
    if not q_words or not answer.strip():
        return 0.0
    return min(1.0, len(q_words & a_words) / max(1, len(q_words) * 0.4))


def score_completeness(answer: str, expected_facts: list[str]) -> float:
    if not expected_facts:
        return 1.0 if answer.strip() else 0.0
    lower_ans = answer.lower()
    matched = sum(1 for fact in expected_facts if fact.lower() in lower_ans)
    return matched / len(expected_facts)


def score_faithfulness(answer: str, retrieved_snippets: list[str]) -> float:
    if not answer.strip():
        return 0.0
    if not retrieved_snippets:
        return 1.0 if "not contain" in answer.lower() or "no relevant" in answer.lower() else 0.0
    context_words = set(re.findall(r"[a-z0-9]+", " ".join(retrieved_snippets).lower()))
    ans_words = set(re.findall(r"[a-z0-9]+", answer.lower()))
    if not ans_words:
        return 0.0
    return min(1.0, len(ans_words & context_words) / max(1, len(ans_words) * 0.5))


def score_citation_accuracy(answer: str, retrieved_ids: set[str]) -> float:
    cited = _CITATION_RE.findall(answer)
    if not cited:
        return 1.0 if not retrieved_ids else 0.0
    valid = sum(1 for cid in cited if cid in retrieved_ids)
    return valid / len(cited)
