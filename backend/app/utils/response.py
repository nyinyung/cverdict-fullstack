"""
CVREDICT - API Response Utilities
Version: 1.0.0

Provides standardized JSON response structures
for successful and failed API requests.
"""

# from typing import Any

# ==================================================
# SUCCESS RESPONSE
# ==================================================


def success_response(data: object, message: str) -> dict:
    """
    Generate a standardized successful API response.

    Args:
        data: Response payload.
        message: Human-readable success message.

    Returns:
        {
            "success": True,
            "data": data,
            "message": message
        }
    """

    return {
        "success": True,
        "data": data,
        "message": message,
    }


# ==================================================
# ERROR RESPONSE
# ==================================================


def error_response(message: str, code: str) -> dict:
    """
    Generate a standardized failed API response.

    Args:
        message: Human-readable error message.
        code: Application error code.

    Returns:
        {
            "success": False,
            "data": None,
            "message": message,
            "error_code": code
        }
    """

    return {
        "success": False,
        "data": None,
        "message": message,
        "error_code": code,
    }
