export const MAX_FILE_SIZE = 10 * 1024 * 1024;

export const ACCEPTED_EXTENSIONS = Object.freeze([".pdf", ".docx", ".txt"]);

export const KEYWORD_CATEGORIES = Object.freeze({
  MUST_HAVE: "MUST_HAVE",
  GOOD_TO_HAVE: "GOOD_TO_HAVE",
  NEGATIVE: "NEGATIVE",
});

export const MATCH_TYPES = Object.freeze({
  EXACT: "EXACT",
  PARTIAL: "PARTIAL",
});

export const CLASSIFICATIONS = Object.freeze({
  LULUS: "PASSED",
  DIPERTIMBANGKAN: "CONSIDERED",
  TIDAK_LULUS: "REJECTED",
});

export const SCAN_STATES = Object.freeze({
  IDLE: "idle",
  SCANNING: "scanning",
  ERROR: "error",
  DONE: "done",
});

export const STAGES = Object.freeze({
  INTAKE: "intake",
  RANKING: "ranking",
  DETAIL: "detail",
});
