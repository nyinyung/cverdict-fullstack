import { apiRequest } from "./client";

/**
 * @typedef {Object} CandidateQueryParams
 * @property {"LULUS"|"DIPERTIMBANGKAN"|"TIDAK_LULUS"} [classification]
 * @property {number} [min_score]
 * @property {number} [max_score]
 * @property {string} [sort_by]
 * @property {"asc"|"desc"} [order]
 */

/**
 * Build a query string from the supported candidate filter parameters.
 * Empty, null, and undefined values are skipped.
 *
 * @param {CandidateQueryParams} [params]
 * @returns {string} Query string including the leading "?" or an empty string.
 */
function buildQueryString(params) {
  if (!params || typeof params !== "object") {
    return "";
  }

  const searchParams = new URLSearchParams();
  const allowedKeys = [
    "classification",
    "min_score",
    "max_score",
    "sort_by",
    "order",
  ];

  allowedKeys.forEach((key) => {
    const value = params[key];
    if (value !== undefined && value !== null && value !== "") {
      searchParams.append(key, String(value));
    }
  });

  const query = searchParams.toString();
  return query ? `?${query}` : "";
}

/**
 * Retrieve ranked candidates, optionally filtered and sorted.
 *
 * @param {CandidateQueryParams} [params] - Optional filter/sort parameters.
 * @returns {Promise<object>} API envelope:
 *   { success, data: [{ id, filename, score, classification, ranking_position }], message }
 */
export async function getCandidates(params) {
  return apiRequest("GET", `/candidates${buildQueryString(params)}`);
}

/**
 * Retrieve the full detail of a single candidate.
 *
 * @param {string} id - UUID of the candidate result.
 * @returns {Promise<object>} API envelope:
 *   { success, data: CandidateDetail (incl. extracted_text, scoring_breakdown), message }
 */
export async function getCandidateDetail(id) {
  if (!id) {
    throw new Error("Candidate ID is required.");
  }

  return apiRequest("GET", `/candidates/${encodeURIComponent(id)}`);
}

/**
 * Delete a candidate result.
 *
 * @param {string} id - UUID of the candidate result.
 * @returns {Promise<object>} API envelope: { success, data: { deleted: true }, message }
 */
export async function deleteCandidate(id) {
  if (!id) {
    throw new Error("Candidate ID is required.");
  }

  return apiRequest("DELETE", `/candidates/${encodeURIComponent(id)}`);
}
