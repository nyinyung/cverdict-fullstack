"""
CVREDICT - Validators
Version: 1.0.0

Provides validation functions for keywords,
screening configurations, and candidate identifiers.
"""

from uuid import UUID
# from typing import Any

# ==================================================
# CONSTANTS
# ==================================================

VALID_KEYWORD_CATEGORIES = {
    "MUST_HAVE",
    "GOOD_TO_HAVE",
    "NEGATIVE",
}

VALID_MATCH_TYPES = {
    "EXACT",
    "PARTIAL",
}


# ==================================================
# KEYWORD VALIDATION
# ==================================================


def validate_keyword(data: dict) -> dict:
    """
    Validate keyword input data.

    Required fields:
        keyword
        category

    Optional fields:
        weight
        match_type
        is_mandatory
        is_active

    Returns:
        {
            "valid": True,
            "message": "Keyword data is valid",
            "data": validated_data
        }

    Raises:
        ValueError: If validation fails.
    """

    if not isinstance(data, dict):
        raise ValueError("Keyword data must be a dictionary.")

    keyword = data.get("keyword")
    category = data.get("category")
    weight = data.get("weight", 10.0)
    match_type = data.get("match_type", "EXACT")
    is_mandatory = data.get("is_mandatory", False)
    is_active = data.get("is_active", True)

    # Validate keyword
    if not isinstance(keyword, str) or not keyword.strip():
        raise ValueError("Keyword cannot be empty.")

    if len(keyword.strip()) > 200:
        raise ValueError("Keyword cannot exceed 200 characters.")

    # Validate category
    if category not in VALID_KEYWORD_CATEGORIES:
        raise ValueError(
            f"Invalid keyword category. " f"Allowed values: {VALID_KEYWORD_CATEGORIES}"
        )

    # Validate weight
    if isinstance(weight, bool) or not isinstance(weight, (int, float)):
        raise ValueError("Keyword weight must be numeric.")

    if weight < 0:
        raise ValueError("Keyword weight cannot be negative.")

    # Validate matching type
    if match_type not in VALID_MATCH_TYPES:
        raise ValueError("Match type must be EXACT or PARTIAL.")

    # Validate boolean fields
    if not isinstance(is_mandatory, bool):
        raise ValueError("is_mandatory must be a boolean.")

    if not isinstance(is_active, bool):
        raise ValueError("is_active must be a boolean.")

    validated_data = {
        "keyword": keyword.strip(),
        "category": category,
        "weight": float(weight),
        "match_type": match_type,
        "is_mandatory": is_mandatory,
        "is_active": is_active,
    }

    return {
        "valid": True,
        "message": "Keyword data is valid",
        "data": validated_data,
    }


# ==================================================
# SCREENING CONFIGURATION VALIDATION
# ==================================================


def validate_screening_config(data: dict) -> dict:
    """
    Validate screening configuration.

    Required fields:
        passing_score
        consideration_score
        max_score
        min_must_have_matches
        require_all_must_have

    Returns:
        {
            "valid": True,
            "message": "Screening configuration is valid",
            "data": validated_config
        }

    Raises:
        ValueError: If configuration is invalid.
    """

    if not isinstance(data, dict):
        raise ValueError("Screening configuration must be a dictionary.")

    required_fields = {
        "passing_score",
        "consideration_score",
        "max_score",
        "min_must_have_matches",
        "require_all_must_have",
    }

    missing_fields = required_fields - data.keys()

    if missing_fields:
        raise ValueError(f"Missing configuration fields: {missing_fields}")

    passing_score = data["passing_score"]
    consideration_score = data["consideration_score"]
    max_score = data["max_score"]
    min_matches = data["min_must_have_matches"]
    require_all = data["require_all_must_have"]

    # Validate numeric values
    numeric_fields = {
        "passing_score": passing_score,
        "consideration_score": consideration_score,
        "max_score": max_score,
    }

    for field, value in numeric_fields.items():

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} must be numeric.")

        if value < 0:
            raise ValueError(f"{field} cannot be negative.")

    # Validate score limits
    if max_score <= 0:
        raise ValueError("Maximum score must be greater than zero.")

    if passing_score > max_score:
        raise ValueError("Passing score cannot exceed maximum score.")

    if consideration_score > passing_score:
        raise ValueError("Consideration score cannot exceed passing score.")

    # Validate minimum MUST_HAVE matches
    if isinstance(min_matches, bool) or not isinstance(min_matches, int):
        raise ValueError("Minimum MUST_HAVE matches must be an integer.")

    if min_matches < 0:
        raise ValueError("Minimum MUST_HAVE matches cannot be negative.")

    # Validate mandatory setting
    if not isinstance(require_all, bool):
        raise ValueError("require_all_must_have must be a boolean.")

    validated_config = {
        "passing_score": float(passing_score),
        "consideration_score": float(consideration_score),
        "max_score": float(max_score),
        "min_must_have_matches": min_matches,
        "require_all_must_have": require_all,
    }

    return {
        "valid": True,
        "message": "Screening configuration is valid",
        "data": validated_config,
    }


# ==================================================
# CANDIDATE ID VALIDATION
# ==================================================


def validate_candidate_id(candidate_id: str) -> bool:
    """
    Validate candidate ID using UUID format.

    Returns:
        True if candidate ID is a valid UUID.
        False otherwise.
    """

    if not isinstance(candidate_id, str):
        return False

    try:
        UUID(candidate_id)
        return True

    except (ValueError, AttributeError, TypeError):
        return False
