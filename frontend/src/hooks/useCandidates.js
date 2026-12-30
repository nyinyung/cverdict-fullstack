import { useCallback, useEffect, useRef, useState } from "react";
import {
  getCandidates,
  getCandidateDetail,
  deleteCandidate,
} from "../api/candidateApi";
import { downloadCSV } from "../api/exportApi";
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

const toCandidateList = (payload) => {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.candidates)) return payload.candidates;
  if (Array.isArray(payload?.items)) return payload.items;
  return [];
};

export function useCandidates() {
  const [candidates, setCandidates] = useState([]);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const pendingCountRef = useRef(0);
  const listRequestRef = useRef(0);
  const detailRequestRef = useRef(0);
  const detailIdRef = useRef(null);
  const paramsRef = useRef(undefined);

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

  const refresh = useCallback(
    async (params) => {
      if (params !== undefined) {
        paramsRef.current = params;
      }

      listRequestRef.current += 1;
      const requestId = listRequestRef.current;

      beginLoading();
      setError(null);

      try {
        const payload = unwrapResponse(await getCandidates(paramsRef.current));

        if (requestId === listRequestRef.current) {
          setCandidates(toCandidateList(payload));
        }
      } catch (err) {
        if (requestId === listRequestRef.current) {
          handleError(err, "Gagal memuat daftar kandidat.");
        }
      } finally {
        endLoading();
      }
    },
    [beginLoading, endLoading, handleError],
  );

  const fetchDetail = useCallback(
    async (id) => {
      detailRequestRef.current += 1;
      const requestId = detailRequestRef.current;

      if (!id) {
        detailIdRef.current = null;
        setSelectedCandidate(null);
        setError("ID kandidat tidak valid.");
        return null;
      }

      if (detailIdRef.current !== id) {
        setSelectedCandidate(null);
      }
      detailIdRef.current = id;

      beginLoading();
      setError(null);

      try {
        const payload = unwrapResponse(await getCandidateDetail(id));
        const detail = payload?.candidate ?? payload ?? null;

        if (requestId !== detailRequestRef.current) {
          return null;
        }

        setSelectedCandidate(detail);
        return detail;
      } catch (err) {
        if (requestId === detailRequestRef.current) {
          setSelectedCandidate(null);
          handleError(err, "Gagal memuat detail kandidat.");
        }
        return null;
      } finally {
        endLoading();
      }
    },
    [beginLoading, endLoading, handleError],
  );

  const removeCandidate = useCallback(
    async (id) => {
      beginLoading();
      setError(null);

      try {
        if (!id) {
          throw new Error("ID kandidat tidak valid.");
        }

        unwrapResponse(await deleteCandidate(id));

        if (detailIdRef.current === id) {
          detailRequestRef.current += 1;
          detailIdRef.current = null;
          setSelectedCandidate(null);
        }

        setCandidates((current) =>
          current.filter((candidate) => candidate.id !== id),
        );

        // Muat ulang agar ranking_position mengikuti perhitungan backend.
        await refresh();
      } catch (err) {
        handleError(err, "Gagal menghapus kandidat.");
        throw err;
      } finally {
        endLoading();
      }
    },
    [beginLoading, endLoading, handleError, refresh],
  );

  const exportRankingCSV = useCallback(async () => {
    beginLoading();
    setError(null);

    try {
      await downloadCSV();
    } catch (err) {
      handleError(err, "Gagal mengekspor ranking ke CSV.");
      throw err;
    } finally {
      endLoading();
    }
  }, [beginLoading, endLoading, handleError]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return {
    candidates,
    selectedCandidate,
    loading,
    error,
    refresh,
    fetchDetail,
    removeCandidate,
    exportRankingCSV,
  };
}

export default useCandidates;
