import { apiDownload } from "./client";

const CSV_ENDPOINT = "/export/csv";
const CSV_FALLBACK_FILENAME = "cvredict-ranking.csv";

/**
 * Download the candidate ranking as a CSV file.
 *
 * Calls GET /api/export/csv and triggers a browser download.
 * The filename is taken from the Content-Disposition header
 * ("cvredict-ranking.csv"), with a fallback if the header is missing.
 *
 * @returns {Promise<void>}
 */
export async function downloadCSV() {
  await apiDownload(CSV_ENDPOINT, CSV_FALLBACK_FILENAME);
}
