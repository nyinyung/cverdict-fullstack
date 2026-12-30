from typing import Any

from app.models.keyword_model import Keyword

CATEGORY_MUST_HAVE = "MUST_HAVE"
CATEGORY_GOOD_TO_HAVE = "GOOD_TO_HAVE"
CATEGORY_NEGATIVE = "NEGATIVE"

MUST_HAVE_SHARE = 0.60
GOOD_TO_HAVE_SHARE = 0.40


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _round(value: float) -> float:
    return round(float(value), 2)


def calculate_score(
    match_results: list[dict[str, Any]],
    keywords: list[Keyword],
    max_score: float,
) -> dict[str, Any]:
    """
    Calculate the weighted candidate score.

    - MUST_HAVE contributes up to 60% of max_score.
    - GOOD_TO_HAVE contributes up to 40% of max_score.
    - NEGATIVE matched keywords deduct their configured weight as a penalty,
      expressed in the same scale as max_score (weights are used as penalty points).
    - Each keyword is counted once regardless of occurrence count.
    - Categories without active keywords contribute zero.
    - Final score is clamped between 0 and max_score (0-100 by default).
    """
    if max_score is None or max_score <= 0:
        max_score = 100.0
    max_score = float(max_score)

    active_keywords: dict[str, Keyword] = {
        kw["id"]: kw for kw in (keywords or []) if kw.get("is_active", True)
    }

    # Totals of configured weights per category (active keywords only)
    must_have_total_weight = 0.0
    good_to_have_total_weight = 0.0

    for kw in active_keywords.values():
        category = kw.get("category")
        weight = max(float(kw.get("weight", 0.0)), 0.0)
        if category == CATEGORY_MUST_HAVE:
            must_have_total_weight += weight
        elif category == CATEGORY_GOOD_TO_HAVE:
            good_to_have_total_weight += weight

    # Matched weights per category (each keyword counted once)
    must_have_matched_weight = 0.0
    good_to_have_matched_weight = 0.0
    negative_penalty_raw = 0.0

    must_have_matched = 0
    good_to_have_matched = 0
    negative_matched = 0

    counted_keyword_ids: set[str] = set()

    for result in match_results or []:
        keyword_id = result.get("keyword_id")
        if keyword_id in counted_keyword_ids:
            continue
        if keyword_id not in active_keywords:
            continue
        counted_keyword_ids.add(keyword_id)

        if not result.get("matched", False):
            continue

        category = active_keywords[keyword_id].get("category")
        weight = max(float(active_keywords[keyword_id].get("weight", 0.0)), 0.0)

        if category == CATEGORY_MUST_HAVE:
            must_have_matched += 1
            must_have_matched_weight += weight
        elif category == CATEGORY_GOOD_TO_HAVE:
            good_to_have_matched += 1
            good_to_have_matched_weight += weight
        elif category == CATEGORY_NEGATIVE:
            negative_matched += 1
            negative_penalty_raw += weight

    # Category scores
    if must_have_total_weight > 0:
        must_have_score = (must_have_matched_weight / must_have_total_weight) * (
            max_score * MUST_HAVE_SHARE
        )
    else:
        must_have_score = 0.0

    if good_to_have_total_weight > 0:
        good_to_have_score = (
            good_to_have_matched_weight / good_to_have_total_weight
        ) * (max_score * GOOD_TO_HAVE_SHARE)
    else:
        good_to_have_score = 0.0

    # Negative penalty: configured weights are deducted directly from the score
    negative_penalty = _clamp(negative_penalty_raw, 0.0, max_score)

    raw_final = must_have_score + good_to_have_score - negative_penalty
    final_score = _clamp(raw_final, 0.0, max_score)

    return {
        "score": _round(final_score),
        "must_have_matched": must_have_matched,
        "good_to_have_matched": good_to_have_matched,
        "negative_matched": negative_matched,
        "scoring_breakdown": {
            "must_have_score": _round(must_have_score),
            "good_to_have_score": _round(good_to_have_score),
            "negative_penalty": _round(negative_penalty),
            "final_score": _round(final_score),
        },
    }
