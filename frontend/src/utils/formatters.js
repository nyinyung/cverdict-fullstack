const EMPTY_VALUE = "—";
const DEFAULT_ERROR_MESSAGE = "An error occurred. Please try again.";
const NETWORK_ERROR_MESSAGE =
  "Unable to connect to the server. Make sure the backend is running.";
const NETWORK_ERROR_PATTERN =
  /failed to fetch|networkerror|load failed|network request failed/i;
const FILE_SIZE_UNITS = ["B", "KB", "MB", "GB"];

const toFiniteNumber = (value) => {
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }

  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  return null;
};

export const formatScore = (score) => {
  const value = toFiniteNumber(score);

  if (value === null) {
    return EMPTY_VALUE;
  }

  return value.toLocaleString("en-US", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 1,
    useGrouping: false,
  });
};

export const formatFileSize = (bytes) => {
  const value = toFiniteNumber(bytes);

  if (value === null || value < 0) {
    return EMPTY_VALUE;
  }

  let size = value;
  let unitIndex = 0;

  while (
    Number(size.toFixed(1)) >= 1024 &&
    unitIndex < FILE_SIZE_UNITS.length - 1
  ) {
    size /= 1024;
    unitIndex += 1;
  }

  const rounded = unitIndex === 0 ? Math.round(size) : Number(size.toFixed(1));

  return `${rounded} ${FILE_SIZE_UNITS[unitIndex]}`;
};

export const formatDateTime = (isoString) => {
  if (!isoString) {
    return EMPTY_VALUE;
  }

  const date = new Date(isoString);

  if (Number.isNaN(date.getTime())) {
    return EMPTY_VALUE;
  }

  return new Intl.DateTimeFormat("en-US", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
};

const readErrorMessage = (error, visited) => {
  if (typeof error === "string") {
    const message = error.trim();

    if (!message) {
      return null;
    }

    return NETWORK_ERROR_PATTERN.test(message)
      ? NETWORK_ERROR_MESSAGE
      : message;
  }

  if (!error || typeof error !== "object" || visited.has(error)) {
    return null;
  }

  visited.add(error);

  if (Array.isArray(error)) {
    const messages = error
      .map((item) => readErrorMessage(item?.msg ?? item, visited))
      .filter(Boolean);

    return messages.length > 0 ? messages.join("; ") : null;
  }

  const candidates = [
    error.response?.data,
    error.data,
    error.message,
    error.detail,
    error.error,
  ];

  for (const candidate of candidates) {
    const message = readErrorMessage(candidate, visited);

    if (message) {
      return message;
    }
  }

  return null;
};

export const extractErrorMessage = (
  error,
  fallbackMessage = DEFAULT_ERROR_MESSAGE,
) => readErrorMessage(error, new Set()) ?? fallbackMessage;
