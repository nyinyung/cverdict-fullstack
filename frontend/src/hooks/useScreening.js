import { useCallback, useEffect, useRef, useState } from "react";
import {
  runAllScreening,
  getScreeningConfig,
  updateScreeningConfig,
  getScreeningSummary,
} from "../api/screeningApi";
import { extractErrorMessage } from "../utils/formatters";

// Menerima envelope { success, data, message } maupun payload yang sudah dibuka.
const unwrapResponse = (response) => {
  if (response && typeof response === "object" && "success" in response) {
    if (response.success === false) {
      throw new Error(response.message || "Permintaan gagal diproses.");
    }
    return response.data;
  }
  return response;
};

export function useScreening() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState(null);
  const [config, setConfig] = useState(null);

  const pendingCountRef = useRef(0);
  const summaryRequestRef = useRef(0);
  const configRequestRef = useRef(0);

  const beginLoading = useCallback(() => {
    pendingCountRef.current += 1;
    setLoading(true);
  }, []);

  const endLoading = useCallback(() => {
    pendingCountRef.current = Math.max(0, pendingCountRef.current - 1);
    setLoading(pendingCountRef.current > 0);
  }, []);

  const handleError = useCallback((err, fallback) => {
    setError(extractErrorMessage(err) || fallback);
  }, []);

  const refreshSummary = useCallback(async () => {
    summaryRequestRef.current += 1;
    const requestId = summaryRequestRef.current;

    beginLoading();
    setError(null);

    try {
      const payload = unwrapResponse(await getScreeningSummary());

      if (requestId === summaryRequestRef.current) {
        setSummary(payload?.summary ?? payload ?? null);
      }
    } catch (err) {
      if (requestId === summaryRequestRef.current) {
        handleError(err, "Gagal memuat ringkasan screening.");
      }
    } finally {
      endLoading();
    }
  }, [beginLoading, endLoading, handleError]);

  const refreshConfig = useCallback(async () => {
    configRequestRef.current += 1;
    const requestId = configRequestRef.current;

    beginLoading();
    setError(null);

    try {
      const payload = unwrapResponse(await getScreeningConfig());

      if (requestId === configRequestRef.current) {
        setConfig(payload?.config ?? payload ?? null);
      }
    } catch (err) {
      if (requestId === configRequestRef.current) {
        handleError(err, "Gagal memuat konfigurasi screening.");
      }
    } finally {
      endLoading();
    }
  }, [beginLoading, endLoading, handleError]);

  // Error diteruskan agar startScan dapat menampilkan status gagal.
  const runAll = useCallback(async () => {
    beginLoading();
    setError(null);

    try {
      const payload = unwrapResponse(await runAllScreening());
      await refreshSummary();
      return payload;
    } catch (err) {
      handleError(err, "Proses screening gagal.");
      throw err;
    } finally {
      endLoading();
    }
  }, [beginLoading, endLoading, handleError, refreshSummary]);

  const saveConfig = useCallback(
    async (nextConfig) => {
      beginLoading();
      setError(null);

      try {
        if (!nextConfig) {
          throw new Error("Konfigurasi screening tidak valid.");
        }

        unwrapResponse(await updateScreeningConfig(nextConfig));
        await refreshConfig();
      } catch (err) {
        handleError(err, "Gagal menyimpan konfigurasi screening.");
        throw err;
      } finally {
        endLoading();
      }
    },
    [beginLoading, endLoading, handleError, refreshConfig],
  );

  useEffect(() => {
    refreshConfig();
    refreshSummary();
  }, [refreshConfig, refreshSummary]);

  return {
    loading,
    error,
    summary,
    config,
    runAll,
    refreshSummary,
    refreshConfig,
    saveConfig,
  };
}

export default useScreening;
