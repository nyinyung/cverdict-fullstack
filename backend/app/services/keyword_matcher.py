import re
from typing import Any

from app.models.keyword_model import Keyword

CATEGORY_MUST_HAVE = "MUST_HAVE"
CATEGORY_GOOD_TO_HAVE = "GOOD_TO_HAVE"
CATEGORY_NEGATIVE = "NEGATIVE"

MATCH_TYPE_EXACT = "EXACT"
MATCH_TYPE_PARTIAL = "PARTIAL"


def _normalize_for_matching(value: str) -> str:
    """Lowercase and collapse whitespace so text and keyword are comparable."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value.lower()).strip()


def _build_exact_pattern(keyword_text: str) -> re.Pattern:
    """
    Build a case-insensitive whole-word pattern.

    Uses lookarounds on word characters instead of \\b so that keywords
    that start or end with punctuation (e.g. "C++", "C#", ".NET") are still
    matched correctly while preventing matches inside unrelated words
    (e.g. "java" must not match "javascript").
    """
    tokens = keyword_text.split(" ")
    escaped = r"\s+".join(re.escape(token) for token in tokens if token != "")
    return re.compile(
        r"(?<![A-Za-z0-9_])" + escaped + r"(?![A-Za-z0-9_])",
        re.IGNORECASE,
    )


def _count_exact(text: str, keyword_text: str) -> int:
    pattern = _build_exact_pattern(keyword_text)
    return len(pattern.findall(text))


def _count_partial(text: str, keyword_text: str) -> int:
    if keyword_text == "":
        return 0
    count = 0
    start = 0
    while True:
        index = text.find(keyword_text, start)
        if index == -1:
            break
        count += 1
        start = index + len(keyword_text)
    return count


def match_keywords(text: str, keywords: list[Keyword]) -> list[dict[str, Any]]:
    """
    Match configured keywords against CV text using literal matching only.

    EXACT   -> case-insensitive whole-word matching.
    PARTIAL -> case-insensitive substring matching.
    Inactive keywords are ignored. No semantic matching is performed.
    """
    results: list[dict[str, Any]] = []

    if not isinstance(text, str):
        text = ""
    if keywords is None:
        return results

    normalized_text = _normalize_for_matching(text)

    for kw in keywords:
        if not kw.get("is_active", True):
            continue

        raw_keyword = kw.get("keyword", "")
        normalized_keyword = _normalize_for_matching(raw_keyword)

        if normalized_keyword == "":
            continue

        match_type = str(kw.get("match_type", MATCH_TYPE_EXACT)).upper()

        if match_type == MATCH_TYPE_PARTIAL:
            occurrence_count = _count_partial(normalized_text, normalized_keyword)
        else:
            occurrence_count = _count_exact(normalized_text, normalized_keyword)

        results.append(
            {
                "keyword_id": kw.get("id", ""),
                "keyword": raw_keyword,
                "category": kw.get("category", ""),
                "matched": occurrence_count > 0,
                "occurrence_count": occurrence_count,
                "weight": float(kw.get("weight", 0.0)),
            }
        )

    return results
