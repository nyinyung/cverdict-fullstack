"""
CVREDICT - In-Memory Storage
Version: 1.0.0

Stores all application data in Python dictionaries.

IMPORTANT:
- No database is used.
- No persistent storage is used.
- Data is lost when the backend restarts.
- Uploaded binary files are not stored here.
"""

# from typing import Any

from app.models.cv_model import CVFile
from app.models.keyword_model import Keyword
from app.models.candidate_model import CandidateResult
from app.models.screening_model import ScreeningConfig

# ==================================================
# IN-MEMORY DATA STORES
# ==================================================

cv_files: dict[str, CVFile] = {}

keywords: dict[str, Keyword] = {}

candidate_results: dict[str, CandidateResult] = {}

keyword_match_results: dict[str, dict] = {}


# ==================================================
# DEFAULT SCREENING CONFIGURATION
# ==================================================

_DEFAULT_SCREENING_CONFIG: ScreeningConfig = {
    "passing_score": 70.0,
    "consideration_score": 40.0,
    "max_score": 100.0,
    "min_must_have_matches": 1,
    "require_all_must_have": False,
}

screening_config: ScreeningConfig = _DEFAULT_SCREENING_CONFIG.copy()


# ==================================================
# STORE RESET
# ==================================================


def reset_store() -> None:
    """
    Reset all application data to default values.

    Clears:
        - CV files
        - Keywords
        - Candidate results
        - Keyword match results

    Restores default screening configuration.
    """

    global screening_config

    cv_files.clear()
    keywords.clear()
    candidate_results.clear()
    keyword_match_results.clear()

    screening_config = _DEFAULT_SCREENING_CONFIG.copy()


# ==================================================
# CV FILE OPERATIONS
# ==================================================


def get_cv(cv_id: str) -> CVFile | None:
    """Retrieve a CV by its ID."""

    return cv_files.get(cv_id)


def add_cv(cv: CVFile) -> CVFile:
    """Add a new CV to memory storage."""

    if cv["id"] in cv_files:
        raise ValueError(f"CV with ID '{cv['id']}' already exists.")

    cv_files[cv["id"]] = cv

    return cv


def delete_cv(cv_id: str) -> bool:
    """
    Delete a CV and its associated screening results.

    Returns:
        True if deleted, otherwise False.
    """

    if cv_id not in cv_files:
        return False

    del cv_files[cv_id]

    # Remove associated candidate results.
    result_ids = [
        result_id
        for result_id, result in candidate_results.items()
        if result["cv_id"] == cv_id
    ]

    for result_id in result_ids:
        delete_candidate_result(result_id)

    return True


def get_all_cvs() -> list[CVFile]:
    """Return all uploaded CV records."""

    return list(cv_files.values())


# ==================================================
# KEYWORD OPERATIONS
# ==================================================


def add_keyword(keyword: Keyword) -> Keyword:
    """Add a keyword to memory storage."""

    if keyword["id"] in keywords:
        raise ValueError(f"Keyword with ID '{keyword['id']}' already exists.")

    keywords[keyword["id"]] = keyword

    return keyword


def get_keyword(keyword_id: str) -> Keyword | None:
    """Retrieve a keyword by its ID."""

    return keywords.get(keyword_id)


def get_all_keywords() -> list[Keyword]:
    """Return all registered keywords."""

    return list(keywords.values())


def update_keyword(keyword_id: str, data: dict) -> Keyword | None:
    """
    Update an existing keyword.

    Only supplied fields are updated.
    The keyword ID cannot be changed.
    """

    keyword = keywords.get(keyword_id)

    if keyword is None:
        return None

    allowed_fields = {
        "keyword",
        "category",
        "weight",
        "match_type",
        "is_mandatory",
        "is_active",
    }

    for field, value in data.items():
        if field in allowed_fields and value is not None:
            keyword[field] = value

    return keyword


def delete_keyword(keyword_id: str) -> bool:
    """Delete a keyword from memory storage."""

    if keyword_id not in keywords:
        return False

    del keywords[keyword_id]

    # Remove historical match records for this keyword.
    for result_id in list(keyword_match_results.keys()):
        records = keyword_match_results[result_id]

        if isinstance(records, list):
            keyword_match_results[result_id] = [
                record for record in records if record.get("keyword_id") != keyword_id
            ]

    return True


# ==================================================
# CANDIDATE RESULT OPERATIONS
# ==================================================


def save_candidate_result(result: CandidateResult) -> CandidateResult:
    """
    Save a candidate screening result.

    If the candidate already has a screening result,
    replace the previous result to prevent duplicates.
    """

    result_id = result["id"]
    cv_id = result["cv_id"]

    # Remove previous screening results for this CV.
    previous_result_ids = [
        existing_id
        for existing_id, existing_result in candidate_results.items()
        if existing_result["cv_id"] == cv_id and existing_id != result_id
    ]

    for existing_id in previous_result_ids:
        delete_candidate_result(existing_id)

    candidate_results[result_id] = result

    return result


def get_candidate_result(result_id: str) -> CandidateResult | None:
    """Retrieve a candidate result by its ID."""

    return candidate_results.get(result_id)


def get_all_candidate_results() -> list[CandidateResult]:
    """Return all candidate screening results."""

    return list(candidate_results.values())


def delete_candidate_result(result_id: str) -> bool:
    """Delete a candidate result and its match records."""

    if result_id not in candidate_results:
        return False

    del candidate_results[result_id]

    keyword_match_results.pop(result_id, None)

    # Reset ranking positions.
    sorted_results = sorted(
        candidate_results.values(),
        key=lambda item: (
            -item["score"],
            -item["must_have_matched"],
            -item["good_to_have_matched"],
        ),
    )

    for position, result in enumerate(sorted_results, start=1):
        result["ranking_position"] = position

    return True


# ==================================================
# SCREENING CONFIGURATION OPERATIONS
# ==================================================


def get_screening_config() -> ScreeningConfig:
    """Return the current screening configuration."""

    return screening_config.copy()


def update_screening_config(config: ScreeningConfig) -> ScreeningConfig:
    """Replace the current screening configuration."""

    global screening_config

    screening_config = config.copy()

    return screening_config.copy()


# ==================================================
# CLEAR ALL DATA
# ==================================================


def clear_all_data() -> None:
    """
    Clear all application data.

    Restores the default screening configuration.
    """

    reset_store()


# ==================================================
# STORAGE STATISTICS
# ==================================================


def get_store_statistics() -> dict[str, int]:
    """
    Return basic in-memory storage statistics.

    Useful for dashboard and debugging purposes.
    """

    return {
        "total_cvs": len(cv_files),
        "total_keywords": len(keywords),
        "total_candidates": len(candidate_results),
        "total_keyword_match_results": len(keyword_match_results),
    }
