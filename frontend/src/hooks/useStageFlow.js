import { useCallback, useEffect, useRef, useState } from "react";
import { extractErrorMessage } from "../utils/formatters";

const VALID_STAGES = ["intake", "ranking", "detail"];
const DONE_STATE_DURATION_MS = 600;
const DEFAULT_SCAN_ERROR = "Proses scan gagal. Silakan coba lagi.";

export function useStageFlow() {
  const [openingDone, setOpeningDone] = useState(false);
  const [activeStage, setActiveStage] = useState("intake");
  const [selectedCandidateId, setSelectedCandidateId] = useState(null);
  const [scanState, setScanState] = useState("idle");
  const [scanErrorMessage, setScanErrorMessage] = useState(null);

  const scanningRef = useRef(false);
  const mountedRef = useRef(true);
  const doneTimerRef = useRef(null);

  const clearDoneTimer = useCallback(() => {
    if (doneTimerRef.current !== null) {
      clearTimeout(doneTimerRef.current);
      doneTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;
      clearDoneTimer();
    };
  }, [clearDoneTimer]);

  const completeOpening = useCallback(() => {
    setOpeningDone(true);
  }, []);

  const goToStage = useCallback(
    (stage) => {
      if (!VALID_STAGES.includes(stage)) return;

      // Stage detail membutuhkan kandidat terpilih.
      if (stage === "detail") {
        setActiveStage(selectedCandidateId ? "detail" : "ranking");
        return;
      }

      setActiveStage(stage);
    },
    [selectedCandidateId],
  );

  const openCandidateDetail = useCallback((id) => {
    if (!id) return;
    setSelectedCandidateId(id);
    setActiveStage("detail");
  }, []);

  const closeCandidateDetail = useCallback(() => {
    setSelectedCandidateId(null);
    setActiveStage("ranking");
  }, []);

  const startScan = useCallback(
    async (scanFn) => {
      // Cegah screening ganda ketika tombol ditekan berulang kali.
      if (scanningRef.current) return false;

      scanningRef.current = true;
      clearDoneTimer();
      setScanErrorMessage(null);
      setScanState("scanning");

      try {
        if (typeof scanFn !== "function") {
          throw new Error("Fungsi scan tidak tersedia.");
        }

        const result = await scanFn();

        if (result?.success === false) {
          throw new Error(result.message || DEFAULT_SCAN_ERROR);
        }

        if (!mountedRef.current) return true;

        setSelectedCandidateId(null);
        setActiveStage("ranking");
        setScanState("done");

        doneTimerRef.current = setTimeout(() => {
          doneTimerRef.current = null;
          setScanState("idle");
        }, DONE_STATE_DURATION_MS);

        return true;
      } catch (err) {
        if (mountedRef.current) {
          setScanErrorMessage(extractErrorMessage(err) || DEFAULT_SCAN_ERROR);
          setScanState("error");
        }
        return false;
      } finally {
        scanningRef.current = false;
      }
    },
    [clearDoneTimer],
  );

  const resetScanError = useCallback(() => {
    if (scanningRef.current) return;
    setScanErrorMessage(null);
    setScanState("idle");
  }, []);

  return {
    openingDone,
    completeOpening,
    activeStage,
    goToStage,
    selectedCandidateId,
    openCandidateDetail,
    closeCandidateDetail,
    scanState,
    scanErrorMessage,
    startScan,
    resetScanError,
  };
}

export default useStageFlow;
