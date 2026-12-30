import { apiRequest } from "./client";

/**
 * Upload one or more CV files.
 *
 * @param {File[]} files - Array of File objects (PDF, DOCX, TXT).
 * @returns {Promise<object>} API envelope:
 *   { success, data: { uploaded: [...], failed: [...] }, message }
 */
export async function uploadCV(files) {
  const fileList = Array.from(files || []);

  if (fileList.length === 0) {
    throw new Error("Please select at least one CV file to upload.");
  }

  const formData = new FormData();
  fileList.forEach((file) => {
    formData.append("files", file, file.name);
  });

  return apiRequest("POST", "/upload", formData);
}

/**
 * Retrieve all uploaded CVs in the current session.
 *
 * @returns {Promise<object>} API envelope:
 *   { success, data: [{ id, filename, file_size, parse_status }], message }
 */
export async function getUploadedCVs() {
  return apiRequest("GET", "/upload");
}

/**
 * Delete an uploaded CV by its ID.
 *
 * @param {string} cvId - UUID of the CV.
 * @returns {Promise<object>} API envelope: { success, data: { deleted: true }, message }
 */
export async function deleteUploadedCV(cvId) {
  if (!cvId) {
    throw new Error("CV ID is required.");
  }

  return apiRequest("DELETE", `/upload/${encodeURIComponent(cvId)}`);
}
