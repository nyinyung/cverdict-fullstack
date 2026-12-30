import { apiRequest } from "./client";

/**
 * @typedef {Object} ScreeningConfigInput
 * @property {number} passing_score
 * @property {number} consideration_score
 * @property {number} max_score
 * @property {number} min_must_have_matches
 * @property {boolean} require_all_must_have
 */

/**
 * Run screening for a single CV.
 *
 * Blueprint signature: runScreening() -> Promise<object>
 * The optional cvId argument is used to build the request body
 * { "cv_id": "uuid" } as defined in POST /screening/run.
 *
 * @param {string} cvId - UUID of the CV to screen.
 * @returns {Promise<object>} API envelope: { success, data: CandidateResult, message }
 */
export async function runScreening(cvId) {
  if (!cvId) {
    throw new Error("CV ID is required to run screening.");
  }

  return apiRequest("POST", "/screening/run", { cv_id: cvId });
}

/**
 * Run bulk screening for all uploaded CVs.
 *
 * @returns {Promise<object>} API envelope:
 *   { success, data: { total_processed, total_passed, total_considered, total_rejected, results }, message }
 */
export async function runAllScreening() {
  return apiRequest("POST", "/screening/run-all", {});
}

/**
 * Retrieve the current screening configuration.
 *
 * @returns {Promise<object>} API envelope: { success, data: ScreeningConfig, message }
 */
export async function getScreeningConfig() {
  return apiRequest("GET", "/screening/config");
}

/**
 * Update the screening configuration.
 *
 * @param {ScreeningConfigInput} data - Configuration payload.
 * @returns {Promise<object>} API envelope: { success, data: ScreeningConfig, message }
 */
export async function updateScreeningConfig(data) {
  if (!data || typeof data !== "object") {
    throw new Error("Screening configuration data is required.");
  }

  return apiRequest("PUT", "/screening/config", data);
}

/**
 * Retrieve the screening summary (totals, average score, top candidate).
 *
 * @returns {Promise<object>} API envelope:
 *   { success, data: { total_cvs, total_screened, total_passed, total_considered,
 *     total_rejected, average_score, top_candidate }, message }
 */
export async function getScreeningSummary() {
  return apiRequest("GET", "/screening/summary");
}
