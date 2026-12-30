from app.models.screening_model import ScreeningConfig

CLASSIFICATION_LULUS = "LULUS"
CLASSIFICATION_DIPERTIMBANGKAN = "DIPERTIMBANGKAN"
CLASSIFICATION_TIDAK_LULUS = "TIDAK_LULUS"


def classify_candidate(
    score: float,
    must_have_matched: int,
    must_have_total: int,
    config: ScreeningConfig,
) -> str:
    """
    Classify a candidate based on score and MUST_HAVE fulfilment.

    LULUS:
        - score >= passing_score
        - if require_all_must_have is true, every MUST_HAVE keyword is matched
        - must_have_matched >= min_must_have_matches (capped by must_have_total,
          so the minimum can never exceed what is configurable)

    DIPERTIMBANGKAN:
        - score >= consideration_score but passing conditions are not fully met

    TIDAK_LULUS:
        - score < consideration_score
    """
    passing_score = float(config.get("passing_score", 70.0))
    consideration_score = float(config.get("consideration_score", 40.0))
    min_must_have_matches = int(config.get("min_must_have_matches", 0))
    require_all_must_have = bool(config.get("require_all_must_have", False))

    score = float(score or 0.0)
    must_have_matched = max(int(must_have_matched or 0), 0)
    must_have_total = max(int(must_have_total or 0), 0)
    min_must_have_matches = max(min_must_have_matches, 0)

    all_must_have_satisfied = True
    if require_all_must_have:
        all_must_have_satisfied = must_have_matched >= must_have_total

    effective_minimum = min(min_must_have_matches, must_have_total)
    minimum_satisfied = must_have_matched >= effective_minimum

    passing_conditions_met = (
        score >= passing_score and all_must_have_satisfied and minimum_satisfied
    )

    if passing_conditions_met:
        return CLASSIFICATION_LULUS

    if score >= consideration_score:
        return CLASSIFICATION_DIPERTIMBANGKAN

    return CLASSIFICATION_TIDAK_LULUS
