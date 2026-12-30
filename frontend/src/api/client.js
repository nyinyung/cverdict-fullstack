const API_BASE_URL = (
  (typeof import.meta !== "undefined" &&
    import.meta.env &&
    import.meta.env.VITE_API_BASE_URL) ||
  "http://localhost:8000/api"
).replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(
    message,
    { status = 0, errorCode = "INTERNAL_SERVER_ERROR", data = null } = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
    this.data = data;
  }
}

function buildUrl(endpoint) {
  const normalized = String(endpoint || "").startsWith("/")
    ? endpoint
    : `/${endpoint || ""}`;
  return `${API_BASE_URL}${normalized}`;
}

function isFormData(body) {
  return typeof FormData !== "undefined" && body instanceof FormData;
}

async function parseResponseBody(response) {
  if (response.status === 204) {
    return null;
  }

  const contentType = response.headers.get("content-type") || "";

  if (contentType.includes("application/json")) {
    try {
      return await response.json();
    } catch (error) {
      return null;
    }
  }

  try {
    const text = await response.text();
    return text === "" ? null : text;
  } catch (error) {
    return null;
  }
}

function extractErrorMessage(payload, fallback) {
  if (payload && typeof payload === "object") {
    if (typeof payload.message === "string" && payload.message) {
      return payload.message;
    }
    if (typeof payload.detail === "string" && payload.detail) {
      return payload.detail;
    }
    if (Array.isArray(payload.detail) && payload.detail.length > 0) {
      const first = payload.detail[0];
      if (first && typeof first.msg === "string") {
        const location = Array.isArray(first.loc) ? first.loc.join(".") : "";
        return location ? `${location}: ${first.msg}` : first.msg;
      }
    }
  }
  if (typeof payload === "string" && payload) {
    return payload;
  }
  return fallback;
}

function extractErrorCode(payload, status) {
  if (
    payload &&
    typeof payload === "object" &&
    typeof payload.error_code === "string"
  ) {
    return payload.error_code;
  }
  switch (status) {
    case 400:
    case 422:
      return "VALIDATION_ERROR";
    case 404:
      return "NOT_FOUND";
    case 413:
      return "FILE_TOO_LARGE";
    case 415:
      return "UNSUPPORTED_FILE_TYPE";
    default:
      return "INTERNAL_SERVER_ERROR";
  }
}

/**
 * Send an HTTP request to the backend REST API.
 *
 * @template T
 * @param {string} method - HTTP method (GET, POST, PUT, DELETE).
 * @param {string} endpoint - Endpoint path relative to the API base URL, e.g. "/keywords".
 * @param {object|FormData} [body] - Optional request body. Plain objects are sent as JSON,
 *   FormData is sent as multipart/form-data.
 * @returns {Promise<T>} Parsed JSON response (the full API envelope).
 */
export async function apiRequest(method, endpoint, body) {
  const httpMethod = String(method || "GET").toUpperCase();
  const headers = { Accept: "application/json" };
  const options = { method: httpMethod, headers };

  if (
    body !== undefined &&
    body !== null &&
    httpMethod !== "GET" &&
    httpMethod !== "HEAD"
  ) {
    if (isFormData(body)) {
      options.body = body;
    } else {
      headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
  }

  let response;
  try {
    response = await fetch(buildUrl(endpoint), options);
  } catch (networkError) {
    throw new ApiError(
      "Unable to connect to the server. Make sure the backend is running at http://localhost:8000.",
      { status: 0, errorCode: "NETWORK_ERROR" },
    );
  }

  const payload = await parseResponseBody(response);

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(
        payload,
        `Request failed with status ${response.status}`,
      ),
      {
        status: response.status,
        errorCode: extractErrorCode(payload, response.status),
        data:
          payload && typeof payload === "object"
            ? (payload.data ?? null)
            : null,
      },
    );
  }

  if (payload && typeof payload === "object" && payload.success === false) {
    throw new ApiError(
      extractErrorMessage(payload, "Request failed to process"),
      {
        status: response.status,
        errorCode: extractErrorCode(payload, response.status),
        data: payload.data ?? null,
      },
    );
  }

  return payload;
}

/**
 * Download a binary/text file (e.g. CSV) from the backend and trigger a browser download.
 *
 * @param {string} endpoint - Endpoint path relative to the API base URL.
 * @param {string} [fallbackFilename] - Filename used when Content-Disposition is missing.
 * @returns {Promise<void>}
 */
export async function apiDownload(endpoint, fallbackFilename = "download") {
  let response;
  try {
    response = await fetch(buildUrl(endpoint), { method: "GET" });
  } catch (networkError) {
    throw new ApiError(
      "Unable to connect to the server. Make sure the backend is running at http://localhost:8000.",
      { status: 0, errorCode: "NETWORK_ERROR" },
    );
  }

  if (!response.ok) {
    const payload = await parseResponseBody(response);
    throw new ApiError(
      extractErrorMessage(
        payload,
        `Download failed with status ${response.status}`,
      ),
      {
        status: response.status,
        errorCode: extractErrorCode(payload, response.status),
      },
    );
  }

  const disposition = response.headers.get("content-disposition") || "";
  const match = disposition.match(/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i);
  const filename = match ? decodeURIComponent(match[1]) : fallbackFilename;

  const blob = await response.blob();
  const objectUrl = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  window.URL.revokeObjectURL(objectUrl);
}

export { API_BASE_URL };

export default apiRequest;
