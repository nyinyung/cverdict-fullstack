import csv
import io

from app.models.candidate_model import CandidateResult
from app.storage.memory_store import get_cv


def export_candidates_csv(
    candidates: list[CandidateResult],
) -> bytes:
    """Export candidate rankings as CSV."""
    output = io.StringIO()

    fieldnames = [
        "ranking_position",
        "filename",
        "score",
        "classification",
        "must_have_matched",
        "good_to_have_matched",
        "negative_matched",
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for candidate in candidates:
        cv = get_cv(candidate["cv_id"])

        writer.writerow(
            {
                "ranking_position": candidate["ranking_position"],
                "filename": cv["filename"] if cv else "Unknown",
                "score": candidate["score"],
                "classification": candidate["classification"],
                "must_have_matched": candidate["must_have_matched"],
                "good_to_have_matched": candidate["good_to_have_matched"],
                "negative_matched": candidate["negative_matched"],
            }
        )

    return output.getvalue().encode("utf-8-sig")
