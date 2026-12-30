import React, { useEffect, useState } from "react";
import { uploadCV, getUploadedCVs, deleteUploadedCV } from "./api/uploadApi";
import { useKeywords } from "./hooks/useKeywords";
import { useScreening } from "./hooks/useScreening";
import { useCandidates } from "./hooks/useCandidates";
import { useStageFlow } from "./hooks/useStageFlow";
import {
  KEYWORD_CATEGORIES,
  MATCH_TYPES,
  ACCEPTED_EXTENSIONS,
  MAX_FILE_SIZE,
} from "./utils/constants";
import {
  formatScore,
  formatFileSize,
  formatDateTime,
  extractErrorMessage,
} from "./utils/formatters";

const toOptionList = (source, fallback) => {
  if (Array.isArray(source) && source.length > 0) return source;
  if (source && typeof source === "object") {
    const values = Object.values(source);
    if (values.length > 0) return values;
  }
  return fallback;
};

export default function App() {
  const stage = useStageFlow();
  const {
    keywords,
    loading: kwLoading,
    error: kwError,
    refresh: refreshKeywords,
    addKeyword,
    editKeyword,
    removeKeyword,
  } = useKeywords();

  const {
    loading: screenLoading,
    error: screenError,
    summary,
    config,
    runAll,
    refreshSummary,
    refreshConfig,
    saveConfig,
  } = useScreening();

  const {
    candidates,
    selectedCandidate,
    loading: candLoading,
    error: candError,
    refresh: refreshCandidates,
    fetchDetail,
    removeCandidate,
    exportRankingCSV,
  } = useCandidates();

  // Theme inversion state (false = Light Brutalist, true = Inverted Dark Brutalist)
  const [inverted, setInverted] = useState(false);

  // CV Upload state
  const [uploadedCVs, setUploadedCVs] = useState([]);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [notice, setNotice] = useState(null); // { type: 'info' | 'error' | 'success', text: string }

  // Keyword form state
  const [kwForm, setKwForm] = useState({
    keyword: "",
    category: "MUST_HAVE",
    weight: 25,
    match_type: "EXACT",
    is_mandatory: true,
    is_active: true,
  });
  const [editingKwId, setEditingKwId] = useState(null);

  // Screening config form state
  const [cfgForm, setCfgForm] = useState({
    passing_score: 70,
    consideration_score: 40,
    max_score: 100,
    min_must_have_matches: 1,
    require_all_must_have: true,
  });

  // Ranking filters
  const [searchQuery, setSearchQuery] = useState("");
  const [classFilter, setClassFilter] = useState("ALL");

  const categoryOptions = toOptionList(KEYWORD_CATEGORIES, [
    "MUST_HAVE",
    "GOOD_TO_HAVE",
    "NEGATIVE",
  ]);
  const matchTypeOptions = toOptionList(MATCH_TYPES, ["EXACT", "PARTIAL"]);
  const acceptedExtensions = toOptionList(ACCEPTED_EXTENSIONS, [
    ".pdf",
    ".docx",
    ".txt",
  ]);

  const loadUploadedCVs = async () => {
    try {
      const res = await getUploadedCVs();
      const list = Array.isArray(res) ? res : (res?.data ?? []);
      setUploadedCVs(list);
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    }
  };

  const fileInputRef = React.useRef(null);
  const [selectedFileNames, setSelectedFileNames] = useState([]);

  useEffect(() => {
    stage.completeOpening?.();
    loadUploadedCVs();
    refreshKeywords();
    refreshConfig();
    refreshSummary();
    refreshCandidates();
  }, []);

  useEffect(() => {
    if (config) {
      setCfgForm({
        passing_score: config.passing_score ?? 70,
        consideration_score: config.consideration_score ?? 40,
        max_score: config.max_score ?? 100,
        min_must_have_matches: config.min_must_have_matches ?? 1,
        require_all_must_have: Boolean(config.require_all_must_have),
      });
    }
  }, [config]);

  // --- UPLOAD HANDLERS ---
  const handleFileChange = async (e) => {
    const fileList = Array.from(e.target.files || []);
    if (fileList.length === 0) return;

    setSelectedFileNames?.(fileList.map((f) => f.name));

    const oversized = fileList.find((f) => f.size > MAX_FILE_SIZE);
    if (oversized) {
      setNotice({
        type: "error",
        text: `File "${oversized.name}" exceeds the maximum allowed size (${formatFileSize(MAX_FILE_SIZE)}).`,
      });
      e.target.value = "";
      return;
    }

    setUploadLoading(true);
    setNotice(null);
    try {
      await uploadCV(fileList);
      await loadUploadedCVs();
      await refreshSummary();
      setNotice({
        type: "success",
        text: `${fileList.length} CV file(s) uploaded and processed.`,
      });
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    } finally {
      setUploadLoading(false);
      e.target.value = "";
    }
  };

  const formatClassificationLabel = (classification) => {
    switch (classification) {
      case "LULUS":
        return "PASSED";
      case "DIPERTIMBANGKAN":
        return "CONSIDERED";
      case "TIDAK_LULUS":
        return "REJECTED";
      default:
        return classification || "—";
    }
  };

  const handleDeleteCV = async (cvId) => {
    if (!window.confirm("Delete this CV from the current session?")) return;
    setUploadLoading(true);
    setNotice(null);
    try {
      await deleteUploadedCV(cvId);
      await loadUploadedCVs();
      await refreshCandidates();
      await refreshSummary();
      setNotice({ type: "info", text: "CV removed from session." });
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    } finally {
      setUploadLoading(false);
    }
  };

  // --- KEYWORD HANDLERS ---
  const handleKeywordSubmit = async (e) => {
    e.preventDefault();
    if (!kwForm.keyword.trim()) {
      setNotice({ type: "error", text: "Keyword name cannot be empty." });
      return;
    }
    setNotice(null);
    const payload = {
      ...kwForm,
      keyword: kwForm.keyword.trim(),
      weight: Number(kwForm.weight),
    };
    try {
      if (editingKwId) {
        await editKeyword(editingKwId, payload);
        setNotice({ type: "success", text: "Keyword updated." });
      } else {
        await addKeyword(payload);
        setNotice({ type: "success", text: "Keyword created." });
      }
      setKwForm((prev) => ({
        ...prev,
        keyword: "",
      }));
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    }
  };

  const handleStartEditKeyword = (kw) => {
    setEditingKwId(kw.id);
    setKwForm({
      keyword: kw.keyword,
      category: kw.category,
      weight: kw.weight,
      match_type: kw.match_type,
      is_mandatory: Boolean(kw.is_mandatory),
      is_active: kw.is_active !== false,
    });
  };

  const handleDeleteKeyword = async (id) => {
    if (!window.confirm("Delete this keyword?")) return;
    try {
      await removeKeyword(id);
      setNotice({ type: "info", text: "Keyword deleted." });
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    }
  };

  // --- CONFIG HANDLERS ---
  const handleSaveConfig = async (e) => {
    e.preventDefault();
    setNotice(null);
    try {
      await saveConfig({
        passing_score: Number(cfgForm.passing_score),
        consideration_score: Number(cfgForm.consideration_score),
        max_score: Number(cfgForm.max_score),
        min_must_have_matches: Number(cfgForm.min_must_have_matches),
        require_all_must_have: Boolean(cfgForm.require_all_must_have),
      });
      setNotice({ type: "success", text: "Screening configuration saved." });
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    }
  };

  // --- SCREENING HANDLER ---
  const handleRunScreening = async () => {
    setNotice(null);
    const ok = await stage.startScan(async () => {
      await runAll();
      await refreshCandidates();
      await refreshSummary();
    });
    if (ok) {
      stage.goToStage("ranking");
      setNotice({
        type: "success",
        text: "Screening completed. Ranking updated.",
      });
    }
  };

  // --- CANDIDATE & SESSION HANDLERS ---
  const handleOpenDetail = async (id) => {
    setNotice(null);
    await fetchDetail(id);
    stage.openCandidateDetail(id);
  };

  const handleDeleteCandidate = async (id) => {
    if (!window.confirm("Delete this candidate screening result?")) return;
    try {
      await removeCandidate(id);
      await refreshSummary();
      if (stage.selectedCandidateId === id) {
        stage.closeCandidateDetail();
      }
      setNotice({ type: "info", text: "Candidate result deleted." });
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    }
  };

  const handleClearSession = async () => {
    if (
      !window.confirm(
        "Clear all CVs, keywords, and candidate results in this session?",
      )
    )
      return;
    setNotice(null);
    try {
      for (const cv of uploadedCVs) {
        await deleteUploadedCV(cv.id);
      }
      for (const kw of keywords) {
        await removeKeyword(kw.id);
      }
      for (const cand of candidates) {
        await removeCandidate(cand.id);
      }
      await loadUploadedCVs();
      await refreshKeywords();
      await refreshCandidates();
      await refreshSummary();
      setNotice({ type: "info", text: "All session data has been cleared." });
    } catch (err) {
      setNotice({ type: "error", text: extractErrorMessage(err) });
    }
  };

  const filteredCandidates = (candidates || []).filter((c) => {
    const matchClass =
      classFilter === "ALL" || c.classification === classFilter;
    const name = (c.filename || c.cv_id || "").toLowerCase();
    const matchSearch =
      !searchQuery.trim() || name.includes(searchQuery.trim().toLowerCase());
    return matchClass && matchSearch;
  });

  // Brutalist palette with full theme inversion
  const palette = inverted
    ? {
        canvas: "#0A0A0A",
        surface: "#141414",
        surfaceAlt: "#1F1F1F",
        ink: "#F5F5F5",
        inkMuted: "#B3B3B3",
        border: "#F5F5F5",
        accentBg: "#F5F5F5",
        accentInk: "#0A0A0A",
        shadow: "5px 5px 0px #F5F5F5",
        shadowSm: "3px 3px 0px #F5F5F5",
      }
    : {
        canvas: "#EAEAEA",
        surface: "#FFFFFF",
        surfaceAlt: "#F4F4F4",
        ink: "#0A0A0A",
        inkMuted: "#444444",
        border: "#0A0A0A",
        accentBg: "#0A0A0A",
        accentInk: "#FFFFFF",
        shadow: "5px 5px 0px #0A0A0A",
        shadowSm: "3px 3px 0px #0A0A0A",
      };

  const s = {
    page: {
      fontFamily:
        '"JetBrains Mono", "Fira Code", "Courier New", Courier, monospace',
      backgroundColor: palette.canvas,
      color: palette.ink,
      minHeight: "100vh",
      margin: 0,
      padding: "20px",
      borderRadius: 0,
    },
    panel: {
      backgroundColor: palette.surface,
      border: `3px solid ${palette.border}`,
      boxShadow: palette.shadow,
      padding: "16px",
      marginBottom: "20px",
      borderRadius: 0,
    },
    sectionHeader: {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "baseline",
      borderBottom: `2px solid ${palette.border}`,
      paddingBottom: "8px",
      marginBottom: "14px",
      textTransform: "uppercase",
      letterSpacing: "0.06em",
    },
    btn: (active = false, primary = false) => ({
      fontFamily: "inherit",
      fontSize: "12px",
      fontWeight: 700,
      textTransform: "uppercase",
      letterSpacing: "0.04em",
      padding: primary ? "12px 20px" : "7px 12px",
      cursor: "pointer",
      borderRadius: 0,
      border: `2px solid ${palette.border}`,
      backgroundColor: active || primary ? palette.accentBg : palette.surface,
      color: active || primary ? palette.accentInk : palette.ink,
      boxShadow: palette.shadowSm,
    }),
    input: {
      fontFamily: "inherit",
      fontSize: "13px",
      padding: "6px 8px",
      borderRadius: 0,
      border: `2px solid ${palette.border}`,
      backgroundColor: palette.surface,
      color: palette.ink,
    },
    table: {
      width: "100%",
      borderCollapse: "collapse",
      backgroundColor: palette.surface,
      fontSize: "13px",
      border: `2px solid ${palette.border}`,
    },
    th: {
      border: `2px solid ${palette.border}`,
      backgroundColor: palette.accentBg,
      color: palette.accentInk,
      padding: "8px 10px",
      textAlign: "left",
      textTransform: "uppercase",
      fontSize: "11px",
      letterSpacing: "0.05em",
    },
    td: {
      border: `1px solid ${palette.border}`,
      padding: "8px 10px",
      verticalAlign: "top",
    },
    pre: {
      backgroundColor: palette.surfaceAlt,
      border: `2px solid ${palette.border}`,
      padding: "12px",
      whiteSpace: "pre-wrap",
      wordBreak: "break-word",
      maxHeight: "340px",
      overflowY: "auto",
      fontSize: "12px",
      borderRadius: 0,
      margin: 0,
    },
    badge: (filled = false) => ({
      display: "inline-block",
      padding: "2px 6px",
      fontSize: "11px",
      fontWeight: 700,
      textTransform: "uppercase",
      border: `2px solid ${palette.border}`,
      backgroundColor: filled ? palette.accentBg : palette.surfaceAlt,
      color: filled ? palette.accentInk : palette.ink,
      borderRadius: 0,
    }),
  };

  const activeError =
    notice?.type === "error"
      ? notice.text
      : kwError || screenError || candError || stage.scanErrorMessage;

  return (
    <div style={s.page}>
      {/* TOP BRUTALIST HEADER */}
      <header style={s.panel}>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "12px",
            borderBottom: `2px solid ${palette.border}`,
            paddingBottom: "12px",
            marginBottom: "12px",
          }}
        >
          <div>
            <div
              style={{
                fontSize: "11px",
                fontWeight: 700,
                letterSpacing: "0.08em",
              }}
            >
              [SYSTEM // DETERMINISTIC KEYWORD ENGINE // LOCALHOST ONLY]
            </div>
            <h1
              style={{
                margin: "4px 0 0 0",
                fontSize: "24px",
                letterSpacing: "-0.02em",
              }}
            >
              CVREDICT — CV SCANNER &amp; CANDIDATE RANKING
            </h1>
          </div>

          <button
            type="button"
            onClick={() => setInverted((prev) => !prev)}
            style={s.btn(inverted, false)}
            aria-label="Toggle theme inversion"
          >
            {inverted ? "THEME: INVERTED [DARK]" : "THEME: STANDARD [LIGHT]"}
          </button>
        </div>

        {/* STAGE NAVIGATION */}
        <nav
          aria-label="Workflow stages"
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "10px",
            marginBottom: "14px",
          }}
        >
          <button
            type="button"
            onClick={() => stage.goToStage("intake")}
            style={s.btn(stage.activeStage === "intake", false)}
          >
            01 // INTAKE &amp; CRITERIA
          </button>
          <button
            type="button"
            onClick={() => {
              refreshCandidates();
              refreshSummary();
              stage.goToStage("ranking");
            }}
            style={s.btn(stage.activeStage === "ranking", false)}
          >
            02 // RANKING ({candidates.length})
          </button>
          {stage.selectedCandidateId && (
            <button
              type="button"
              onClick={() => stage.goToStage("detail")}
              style={s.btn(stage.activeStage === "detail", false)}
            >
              03 // CANDIDATE DETAIL
            </button>
          )}
        </nav>

        {/* SESSION TELEMETRY */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
            gap: "8px",
          }}
        >
          <div
            style={{
              border: `2px solid ${palette.border}`,
              padding: "8px",
              backgroundColor: palette.surfaceAlt,
            }}
          >
            <div style={{ fontSize: "10px", color: palette.inkMuted }}>
              TOTAL CVs
            </div>
            <div style={{ fontSize: "18px", fontWeight: 700 }}>
              {summary?.total_cvs ?? uploadedCVs.length}
            </div>
          </div>
          <div
            style={{
              border: `2px solid ${palette.border}`,
              padding: "8px",
              backgroundColor: palette.surfaceAlt,
            }}
          >
            <div style={{ fontSize: "10px", color: palette.inkMuted }}>
              PASSED
            </div>
            <div style={{ fontSize: "18px", fontWeight: 700 }}>
              {summary?.passed ?? 0}
            </div>
          </div>
          <div
            style={{
              border: `2px solid ${palette.border}`,
              padding: "8px",
              backgroundColor: palette.surfaceAlt,
            }}
          >
            <div style={{ fontSize: "10px", color: palette.inkMuted }}>
              CONSIDERED
            </div>
            <div style={{ fontSize: "18px", fontWeight: 700 }}>
              {summary?.considered ?? 0}
            </div>
          </div>
          <div
            style={{
              border: `2px solid ${palette.border}`,
              padding: "8px",
              backgroundColor: palette.surfaceAlt,
            }}
          >
            <div style={{ fontSize: "10px", color: palette.inkMuted }}>
              REJECTED
            </div>
            <div style={{ fontSize: "18px", fontWeight: 700 }}>
              {summary?.failed ?? 0}
            </div>
          </div>
          <div
            style={{
              border: `2px solid ${palette.border}`,
              padding: "8px",
              backgroundColor: palette.surfaceAlt,
            }}
          >
            <div style={{ fontSize: "10px", color: palette.inkMuted }}>
              TOP CANDIDATE
            </div>
            <div
              style={{
                fontSize: "13px",
                fontWeight: 700,
                wordBreak: "break-all",
              }}
            >
              {summary?.top_candidate
                ? `${summary.top_candidate.filename || summary.top_candidate.cv_id} (${formatScore(summary.top_candidate.score)})`
                : "NONE"}
            </div>
          </div>
        </div>
      </header>

      {/* NOTICE / ALERT BANNER */}
      {(notice || activeError) &&
        (() => {
          const isError = Boolean(activeError);
          const isSuccess = !isError && notice?.type === "success";

          const alertStyle = isError
            ? {
                backgroundColor: palette.accentBg,
                color: palette.accentInk,
                border: `3px solid ${palette.border}`,
                boxShadow: palette.shadow,
              }
            : isSuccess
              ? {
                  backgroundColor: palette.surface,
                  color: palette.ink,
                  border: `3px solid ${palette.border}`,
                  boxShadow: palette.shadow,
                }
              : {
                  backgroundColor: palette.surfaceAlt,
                  color: palette.ink,
                  border: `3px solid ${palette.border}`,
                  boxShadow: palette.shadow,
                };

          const label = isError ? "ERROR" : isSuccess ? "SUCCESS" : "INFO";

          return (
            <div
              role="alert"
              style={{
                padding: "14px 16px",
                marginBottom: "20px",
                borderRadius: 0,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "12px",
                ...alertStyle,
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "10px",
                  flexWrap: "wrap",
                }}
              >
                <span
                  style={{
                    display: "inline-block",
                    padding: "2px 8px",
                    fontSize: "11px",
                    fontWeight: 700,
                    letterSpacing: "0.06em",
                    textTransform: "uppercase",
                    border: `2px solid ${isError ? palette.accentInk : palette.border}`,
                    backgroundColor: isError
                      ? palette.accentBg
                      : palette.accentInk,
                    color: isError ? palette.accentInk : palette.accentBg,
                  }}
                >
                  [{label}]
                </span>
                <span
                  style={{ fontSize: "13px", fontWeight: isError ? 700 : 500 }}
                >
                  {activeError || notice?.text}
                </span>
              </div>

              <button
                type="button"
                onClick={() => {
                  setNotice(null);
                  stage.resetScanError?.();
                }}
                style={{
                  ...s.btn(false, false),
                  borderColor: isError ? palette.accentInk : palette.border,
                  backgroundColor: isError ? palette.accentBg : palette.surface,
                  color: isError ? palette.accentInk : palette.ink,
                  boxShadow: `3px 3px 0px ${isError ? palette.accentInk : palette.border}`,
                }}
              >
                CLOSE [X]
              </button>
            </div>
          );
        })()}

      {/* SCAN OVERLAY STATE */}
      {stage.scanState === "scanning" && (
        <div style={s.panel}>
          <div
            style={{
              fontSize: "16px",
              fontWeight: 700,
              textTransform: "uppercase",
            }}
          >
            [SCANNING IN PROGRESS // EVALUATING CANDIDATES &amp; COMPUTING
            RANKINGS...]
          </div>
        </div>
      )}

      {stage.scanState === "error" && (
        <div style={s.panel}>
          <div
            style={{ fontSize: "16px", fontWeight: 700, marginBottom: "10px" }}
          >
            [SCREENING FAILED]{" "}
            {stage.scanErrorMessage || "Unexpected error during scan."}
          </div>
          <div style={{ display: "flex", gap: "10px" }}>
            <button
              type="button"
              onClick={handleRunScreening}
              style={s.btn(false, true)}
            >
              RETRY SCAN
            </button>
            <button
              type="button"
              onClick={() => stage.resetScanError()}
              style={s.btn(false, false)}
            >
              RETURN TO STAGE
            </button>
          </div>
        </div>
      )}

      {/* ==================== STAGE 1: INTAKE & CRITERIA ==================== */}
      {stage.activeStage === "intake" && (
        <main>
          {/* 1A. CV UPLOAD */}
          <section style={s.panel}>
            <div style={s.sectionHeader}>
              <h2 style={{ margin: 0, fontSize: "16px" }}>
                01A // CV FILE INTAKE
              </h2>
              <span style={{ fontSize: "11px", color: palette.inkMuted }}>
                MAX {formatFileSize(MAX_FILE_SIZE)} //{" "}
                {acceptedExtensions.join(" ")}
              </span>
            </div>

            <p
              style={{
                marginTop: 0,
                fontSize: "12px",
                color: palette.inkMuted,
              }}
            >
              Upload multiple CVs for local text extraction. Scanned PDFs
              without an embedded text layer are flagged as requiring OCR.
            </p>

            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "10px",
                flexWrap: "wrap",
              }}
            >
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept={acceptedExtensions.join(",")}
                onChange={(e) => {
                  const files = Array.from(e.target.files || []);
                  setSelectedFileNames(files.map((f) => f.name));
                  handleFileChange(e);
                }}
                disabled={uploadLoading}
                style={{ display: "none" }}
              />

              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploadLoading}
                style={s.btn(false, false)}
              >
                CHOOSE CV FILES
              </button>

              <span style={{ fontSize: "12px", color: palette.inkMuted }}>
                {selectedFileNames.length > 0
                  ? selectedFileNames.join(", ")
                  : "NO FILE SELECTED"}
              </span>
            </div>

            <table style={s.table}>
              <thead>
                <tr>
                  <th style={s.th}>#</th>
                  <th style={s.th}>FILENAME</th>
                  <th style={s.th}>EXT</th>
                  <th style={s.th}>SIZE</th>
                  <th style={s.th}>UPLOAD</th>
                  <th style={s.th}>PARSE</th>
                  <th style={s.th}>CREATED</th>
                  <th style={s.th}>ACTION</th>
                </tr>
              </thead>
              <tbody>
                {uploadedCVs.length === 0 ? (
                  <tr>
                    <td style={s.td} colSpan={8}>
                      NO CV FILES IN CURRENT SESSION.
                    </td>
                  </tr>
                ) : (
                  uploadedCVs.map((cv, idx) => (
                    <tr key={cv.id}>
                      <td style={s.td}>{idx + 1}</td>
                      <td style={s.td}>
                        <strong>{cv.filename}</strong>
                      </td>
                      <td style={s.td}>{cv.extension}</td>
                      <td style={s.td}>{formatFileSize(cv.file_size)}</td>
                      <td style={s.td}>
                        <span style={s.badge(cv.upload_status === "SUCCESS")}>
                          {cv.upload_status}
                        </span>
                      </td>
                      <td style={s.td}>
                        <span style={s.badge(cv.parse_status === "SUCCESS")}>
                          {cv.parse_status}
                        </span>
                      </td>
                      <td style={s.td}>{formatDateTime(cv.created_at)}</td>
                      <td style={s.td}>
                        <button
                          type="button"
                          onClick={() => handleDeleteCV(cv.id)}
                          disabled={uploadLoading}
                          style={s.btn(false, false)}
                        >
                          DELETE
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </section>

          {/* 1B. KEYWORD MANAGEMENT */}
          <section style={s.panel}>
            <div style={s.sectionHeader}>
              <h2 style={{ margin: 0, fontSize: "16px" }}>
                01B // KEYWORD CRITERIA
              </h2>
              <span style={{ fontSize: "11px", color: palette.inkMuted }}>
                LITERAL MATCHING ONLY // NO AI OR SEMANTIC INFERENCE
              </span>
            </div>

            <form
              onSubmit={handleKeywordSubmit}
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "12px",
                alignItems: "flex-end",
                backgroundColor: palette.surfaceAlt,
                border: `2px solid ${palette.border}`,
                padding: "12px",
                marginBottom: "14px",
              }}
            >
              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "11px",
                    fontWeight: 700,
                    marginBottom: "4px",
                  }}
                >
                  KEYWORD
                </label>
                <input
                  type="text"
                  value={kwForm.keyword}
                  onChange={(e) =>
                    setKwForm({ ...kwForm, keyword: e.target.value })
                  }
                  placeholder="e.g. Python"
                  required
                  style={{ ...s.input, width: "180px" }}
                />
              </div>

              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "11px",
                    fontWeight: 700,
                    marginBottom: "4px",
                  }}
                >
                  CATEGORY
                </label>
                <select
                  value={kwForm.category}
                  onChange={(e) =>
                    setKwForm({ ...kwForm, category: e.target.value })
                  }
                  style={s.input}
                >
                  {categoryOptions.map((cat) => (
                    <option key={cat} value={cat}>
                      {cat}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "11px",
                    fontWeight: 700,
                    marginBottom: "4px",
                  }}
                >
                  WEIGHT
                </label>
                <input
                  type="number"
                  step="0.5"
                  value={kwForm.weight}
                  onChange={(e) =>
                    setKwForm({ ...kwForm, weight: e.target.value })
                  }
                  style={{ ...s.input, width: "85px" }}
                />
              </div>

              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "11px",
                    fontWeight: 700,
                    marginBottom: "4px",
                  }}
                >
                  MATCH TYPE
                </label>
                <select
                  value={kwForm.match_type}
                  onChange={(e) =>
                    setKwForm({ ...kwForm, match_type: e.target.value })
                  }
                  style={s.input}
                >
                  {matchTypeOptions.map((mt) => (
                    <option key={mt} value={mt}>
                      {mt}
                    </option>
                  ))}
                </select>
              </div>

              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "4px",
                  fontSize: "12px",
                }}
              >
                <label>
                  <input
                    type="checkbox"
                    checked={kwForm.is_mandatory}
                    onChange={(e) =>
                      setKwForm({ ...kwForm, is_mandatory: e.target.checked })
                    }
                  />{" "}
                  MANDATORY
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={kwForm.is_active}
                    onChange={(e) =>
                      setKwForm({ ...kwForm, is_active: e.target.checked })
                    }
                  />{" "}
                  ACTIVE
                </label>
              </div>

              <div style={{ display: "flex", gap: "8px" }}>
                <button
                  type="submit"
                  disabled={kwLoading}
                  style={s.btn(false, true)}
                >
                  {editingKwId ? "UPDATE KEYWORD" : "+ ADD KEYWORD"}
                </button>
                {editingKwId && (
                  <button
                    type="button"
                    onClick={() => {
                      setEditingKwId(null);
                      setKwForm({
                        keyword: "",
                        category: categoryOptions[0] || "MUST_HAVE",
                        weight: 10,
                        match_type: matchTypeOptions[0] || "EXACT",
                        is_mandatory: true,
                        is_active: true,
                      });
                    }}
                    style={s.btn(false, false)}
                  >
                    CANCEL
                  </button>
                )}
              </div>
            </form>

            <table style={s.table}>
              <thead>
                <tr>
                  <th style={s.th}>KEYWORD</th>
                  <th style={s.th}>CATEGORY</th>
                  <th style={s.th}>WEIGHT</th>
                  <th style={s.th}>MATCH</th>
                  <th style={s.th}>MANDATORY</th>
                  <th style={s.th}>ACTIVE</th>
                  <th style={s.th}>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {keywords.length === 0 ? (
                  <tr>
                    <td style={s.td} colSpan={7}>
                      NO KEYWORDS CONFIGURED. ADD SCREENING KEYWORDS ABOVE.
                    </td>
                  </tr>
                ) : (
                  keywords.map((kw) => (
                    <tr key={kw.id}>
                      <td style={s.td}>
                        <strong>{kw.keyword}</strong>
                      </td>
                      <td style={s.td}>
                        <span style={s.badge(kw.category === "MUST_HAVE")}>
                          {kw.category}
                        </span>
                      </td>
                      <td style={s.td}>{kw.weight}</td>
                      <td style={s.td}>{kw.match_type}</td>
                      <td style={s.td}>{kw.is_mandatory ? "YES" : "NO"}</td>
                      <td style={s.td}>
                        {kw.is_active !== false ? "YES" : "NO"}
                      </td>
                      <td style={s.td}>
                        <div style={{ display: "flex", gap: "6px" }}>
                          <button
                            type="button"
                            onClick={() => handleStartEditKeyword(kw)}
                            style={s.btn(false, false)}
                          >
                            EDIT
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteKeyword(kw.id)}
                            style={s.btn(false, false)}
                          >
                            DELETE
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </section>

          {/* 1C. SCREENING CONFIGURATION */}
          <section style={s.panel}>
            <div style={s.sectionHeader}>
              <h2 style={{ margin: 0, fontSize: "16px" }}>
                01C // SCREENING CONFIGURATION
              </h2>
              <span style={{ fontSize: "11px", color: palette.inkMuted }}>
                THRESHOLDS &amp; CLASSIFICATION RULES
              </span>
            </div>

            <form
              onSubmit={handleSaveConfig}
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "14px",
                alignItems: "flex-end",
              }}
            >
              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "11px",
                    fontWeight: 700,
                    marginBottom: "4px",
                  }}
                >
                  PASSING SCORE
                </label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="100"
                  value={cfgForm.passing_score}
                  onChange={(e) =>
                    setCfgForm({ ...cfgForm, passing_score: e.target.value })
                  }
                  style={{ ...s.input, width: "100px" }}
                />
              </div>

              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "11px",
                    fontWeight: 700,
                    marginBottom: "4px",
                  }}
                >
                  CONSIDERATION SCORE
                </label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="100"
                  value={cfgForm.consideration_score}
                  onChange={(e) =>
                    setCfgForm({
                      ...cfgForm,
                      consideration_score: e.target.value,
                    })
                  }
                  style={{ ...s.input, width: "100px" }}
                />
              </div>

              <div>
                <label
                  style={{
                    display: "block",
                    fontSize: "11px",
                    fontWeight: 700,
                    marginBottom: "4px",
                  }}
                >
                  MIN MUST_HAVE MATCHES
                </label>
                <input
                  type="number"
                  min="0"
                  value={cfgForm.min_must_have_matches}
                  onChange={(e) =>
                    setCfgForm({
                      ...cfgForm,
                      min_must_have_matches: e.target.value,
                    })
                  }
                  style={{ ...s.input, width: "110px" }}
                />
              </div>

              <label
                style={{
                  fontSize: "12px",
                  fontWeight: 700,
                  paddingBottom: "6px",
                }}
              >
                <input
                  type="checkbox"
                  checked={cfgForm.require_all_must_have}
                  onChange={(e) =>
                    setCfgForm({
                      ...cfgForm,
                      require_all_must_have: e.target.checked,
                    })
                  }
                />{" "}
                REQUIRE ALL MUST_HAVE KEYWORDS
              </label>

              <button
                type="submit"
                disabled={screenLoading}
                style={s.btn(false, false)}
              >
                SAVE CONFIGURATION
              </button>
            </form>
          </section>

          {/* 1D. PRIMARY SCAN & SESSION RESET */}
          <section style={s.panel}>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "12px",
              }}
            >
              <button
                type="button"
                onClick={handleRunScreening}
                disabled={screenLoading || stage.scanState === "scanning"}
                style={s.btn(false, true)}
              >
                &gt;&gt; RUN SCAN &amp; GENERATE RANKING &lt;&lt;
              </button>

              <button
                type="button"
                onClick={handleClearSession}
                style={s.btn(false, false)}
              >
                CLEAR ALL SESSION DATA
              </button>
            </div>
          </section>
        </main>
      )}

      {/* ==================== STAGE 2: RANKING ==================== */}
      {stage.activeStage === "ranking" && (
        <main style={s.panel}>
          <div style={s.sectionHeader}>
            <h2 style={{ margin: 0, fontSize: "16px" }}>
              02 // CANDIDATE RANKING ARCHIVE
            </h2>
            <button
              type="button"
              onClick={() => stage.goToStage("intake")}
              style={s.btn(false, false)}
            >
              &lt;&lt; BACK TO INTAKE
            </button>
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "12px",
              alignItems: "center",
              justifyContent: "space-between",
              marginBottom: "14px",
              backgroundColor: palette.surfaceAlt,
              border: `2px solid ${palette.border}`,
              padding: "10px",
            }}
          >
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "10px",
                alignItems: "center",
              }}
            >
              <label style={{ fontSize: "12px", fontWeight: 700 }}>
                SEARCH FILE:{" "}
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter filename..."
                  style={s.input}
                />
              </label>

              <label style={{ fontSize: "12px", fontWeight: 700 }}>
                CLASSIFICATION:{" "}
                <select
                  value={classFilter}
                  onChange={(e) => setClassFilter(e.target.value)}
                  style={s.input}
                >
                  <option value="ALL">ALL</option>
                  <option value="LULUS">PASSED</option>
                  <option value="DIPERTIMBANGKAN">CONSIDERED</option>
                  <option value="TIDAK_LULUS">REJECTED</option>
                </select>
              </label>
            </div>

            <button
              type="button"
              onClick={() => exportRankingCSV()}
              style={s.btn(false, true)}
            >
              EXPORT CSV
            </button>
          </div>

          <table style={s.table}>
            <thead>
              <tr>
                <th style={s.th}>RANK</th>
                <th style={s.th}>CV FILENAME</th>
                <th style={s.th}>SCORE</th>
                <th style={s.th}>CLASSIFICATION</th>
                <th style={s.th}>MUST_HAVE</th>
                <th style={s.th}>GOOD_TO_HAVE</th>
                <th style={s.th}>NEGATIVE</th>
                <th style={s.th}>ACTIONS</th>
              </tr>
            </thead>
            <tbody>
              {candLoading ? (
                <tr>
                  <td style={s.td} colSpan={8}>
                    LOADING RANKED CANDIDATES...
                  </td>
                </tr>
              ) : filteredCandidates.length === 0 ? (
                <tr>
                  <td style={s.td} colSpan={8}>
                    NO CANDIDATE RESULTS MATCH THE CURRENT FILTER.
                  </td>
                </tr>
              ) : (
                filteredCandidates.map((c) => (
                  <tr key={c.id}>
                    <td style={s.td}>
                      <strong>#{c.ranking_position}</strong>
                    </td>
                    <td style={s.td}>
                      <strong>{c.filename || c.cv_id}</strong>
                    </td>
                    <td style={s.td}>
                      <strong>{formatScore(c.score)}</strong>
                    </td>
                    <td style={s.td}>
                      <span style={s.badge(c.classification === "LULUS")}>
                        {formatClassificationLabel(c.classification)}
                      </span>
                    </td>
                    <td style={s.td}>{c.must_have_matched ?? 0}</td>
                    <td style={s.td}>{c.good_to_have_matched ?? 0}</td>
                    <td style={s.td}>{c.negative_matched ?? 0}</td>
                    <td style={s.td}>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button
                          type="button"
                          onClick={() => handleOpenDetail(c.id)}
                          style={s.btn(false, false)}
                        >
                          INSPECT
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteCandidate(c.id)}
                          style={s.btn(false, false)}
                        >
                          DELETE
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </main>
      )}

      {/* ==================== STAGE 3: CANDIDATE DETAIL ==================== */}
      {stage.activeStage === "detail" && (
        <main style={s.panel}>
          <div style={s.sectionHeader}>
            <h2 style={{ margin: 0, fontSize: "16px" }}>
              03 // CANDIDATE SHEET:{" "}
              {selectedCandidate?.filename || selectedCandidate?.cv_id || ""}
            </h2>
            <button
              type="button"
              onClick={() => stage.closeCandidateDetail()}
              style={s.btn(false, false)}
            >
              &lt;&lt; BACK TO RANKING
            </button>
          </div>

          {!selectedCandidate ? (
            <p>LOADING CANDIDATE DETAILS...</p>
          ) : (
            <div>
              <table style={{ ...s.table, marginBottom: "16px" }}>
                <tbody>
                  <tr>
                    <th style={s.th}>RANK POSITION</th>
                    <td style={s.td}>
                      <strong>#{selectedCandidate.ranking_position}</strong>
                    </td>
                    <th style={s.th}>FINAL SCORE</th>
                    <td style={s.td}>
                      <strong>{formatScore(selectedCandidate.score)}</strong>
                    </td>
                    <th style={s.th}>CLASSIFICATION</th>
                    <td style={s.td}>
                      <span
                        style={s.badge(
                          selectedCandidate.classification === "LULUS",
                        )}
                      >
                        {formatClassificationLabel(
                          selectedCandidate.classification,
                        )}
                      </span>
                    </td>
                  </tr>
                  <tr>
                    <th style={s.th}>MUST_HAVE SCORE</th>
                    <td style={s.td}>
                      {selectedCandidate.scoring_breakdown?.must_have_score ??
                        0}
                    </td>
                    <th style={s.th}>GOOD_TO_HAVE SCORE</th>
                    <td style={s.td}>
                      {selectedCandidate.scoring_breakdown
                        ?.good_to_have_score ?? 0}
                    </td>
                    <th style={s.th}>NEGATIVE PENALTY</th>
                    <td style={s.td}>
                      {selectedCandidate.scoring_breakdown?.negative_penalty ??
                        0}
                    </td>
                  </tr>
                </tbody>
              </table>

              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
                  gap: "16px",
                  marginBottom: "16px",
                }}
              >
                <div
                  style={{
                    border: `2px solid ${palette.border}`,
                    padding: "12px",
                  }}
                >
                  <h3
                    style={{
                      marginTop: 0,
                      fontSize: "13px",
                      textTransform: "uppercase",
                    }}
                  >
                    MATCHED KEYWORDS
                  </h3>
                  <ul
                    style={{ margin: 0, paddingLeft: "18px", fontSize: "12px" }}
                  >
                    {(selectedCandidate.matched_keywords || []).length === 0 ? (
                      <li>NONE</li>
                    ) : (
                      selectedCandidate.matched_keywords.map((kw, i) => (
                        <li key={i} style={{ marginBottom: "4px" }}>
                          {typeof kw === "string"
                            ? kw
                            : `${kw.keyword} [${kw.category || "N/A"}] (x${kw.occurrence_count ?? 1})`}
                        </li>
                      ))
                    )}
                  </ul>
                </div>

                <div
                  style={{
                    border: `2px solid ${palette.border}`,
                    padding: "12px",
                  }}
                >
                  <h3
                    style={{
                      marginTop: 0,
                      fontSize: "13px",
                      textTransform: "uppercase",
                    }}
                  >
                    MISSING KEYWORDS
                  </h3>
                  <ul
                    style={{ margin: 0, paddingLeft: "18px", fontSize: "12px" }}
                  >
                    {(selectedCandidate.missing_keywords || []).length === 0 ? (
                      <li>NONE</li>
                    ) : (
                      selectedCandidate.missing_keywords.map((kw, i) => (
                        <li key={i} style={{ marginBottom: "4px" }}>
                          {typeof kw === "string"
                            ? kw
                            : `${kw.keyword} [${kw.category || "N/A"}]`}
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              </div>

              <div>
                <h3
                  style={{
                    marginTop: 0,
                    fontSize: "13px",
                    textTransform: "uppercase",
                  }}
                >
                  EXTRACTED CV TEXT
                </h3>
                <pre style={s.pre}>
                  {selectedCandidate.extracted_text ||
                    "NO EXTRACTED TEXT AVAILABLE."}
                </pre>
              </div>
            </div>
          )}
        </main>
      )}

      {/* FOOTER */}
      <footer
        style={{
          fontSize: "11px",
          textTransform: "uppercase",
          letterSpacing: "0.06em",
          color: palette.inkMuted,
          borderTop: `2px solid ${palette.border}`,
          paddingTop: "10px",
        }}
      >
        CVREDICT V1.0.0 // BRUTALIST WORKSPACE // IN-MEMORY LOCAL EXECUTION
      </footer>
    </div>
  );
}
