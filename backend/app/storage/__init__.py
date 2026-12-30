"""
CVREDICT - Storage Package
Version: 1.0.0

Exports the in-memory storage module.
"""

from app.storage.memory_store import (
    cv_files,
    keywords,
    candidate_results,
    keyword_match_results,
    reset_store,
    get_cv,
    add_cv,
    delete_cv,
    get_all_cvs,
    add_keyword,
    get_keyword,
    get_all_keywords,
    update_keyword,
    delete_keyword,
    save_candidate_result,
    get_candidate_result,
    get_all_candidate_results,
    delete_candidate_result,
    get_screening_config,
    update_screening_config,
    clear_all_data,
)

__all__ = [
    "cv_files",
    "keywords",
    "candidate_results",
    "keyword_match_results",
    "reset_store",
    "get_cv",
    "add_cv",
    "delete_cv",
    "get_all_cvs",
    "add_keyword",
    "get_keyword",
    "get_all_keywords",
    "update_keyword",
    "delete_keyword",
    "save_candidate_result",
    "get_candidate_result",
    "get_all_candidate_results",
    "delete_candidate_result",
    "get_screening_config",
    "update_screening_config",
    "clear_all_data",
]
