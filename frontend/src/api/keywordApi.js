import { apiRequest } from "./client";

/**
 * @typedef {Object} KeywordInput
 * @property {string} keyword
 * @property {"MUST_HAVE"|"GOOD_TO_HAVE"|"NEGATIVE"} category
 * @property {number} weight
 * @property {"EXACT"|"PARTIAL"} match_type
 * @property {boolean} is_mandatory
 * @property {boolean} is_active
 */

/**
 * Retrieve all configured keywords.
 *
 * @returns {Promise<object>} API envelope: { success, data: Keyword[], message }
 */
export async function getKeywords() {
  return apiRequest("GET", "/keywords");
}

/**
 * Create a new keyword.
 *
 * @param {KeywordInput} data - Keyword payload.
 * @returns {Promise<object>} API envelope: { success, data: Keyword, message }
 */
export async function createKeyword(data) {
  if (!data || typeof data !== "object") {
    throw new Error("Keyword data is required.");
  }

  return apiRequest("POST", "/keywords", data);
}

/**
 * Update an existing keyword.
 *
 * @param {string} id - UUID of the keyword.
 * @param {object} data - Fields to update.
 * @returns {Promise<object>} API envelope: { success, data: Keyword, message }
 */
export async function updateKeyword(id, data) {
  if (!id) {
    throw new Error("Keyword ID is required.");
  }
  if (!data || typeof data !== "object") {
    throw new Error("Keyword data is required.");
  }

  return apiRequest("PUT", `/keywords/${encodeURIComponent(id)}`, data);
}

/**
 * Delete a keyword.
 *
 * @param {string} id - UUID of the keyword.
 * @returns {Promise<object>} API envelope: { success, data: { deleted: true }, message }
 */
export async function deleteKeyword(id) {
  if (!id) {
    throw new Error("Keyword ID is required.");
  }

  return apiRequest("DELETE", `/keywords/${encodeURIComponent(id)}`);
}
