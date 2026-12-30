import { useCallback, useEffect, useRef, useState } from "react";
import {
  getKeywords,
  createKeyword,
  updateKeyword,
  deleteKeyword,
} from "../api/keywordApi";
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

const toKeywordList = (payload) => {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.keywords)) return payload.keywords;
  if (Array.isArray(payload?.items)) return payload.items;
  return [];
};

export function useKeywords() {
  const [keywords, setKeywords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const pendingCountRef = useRef(0);
  const listRequestRef = useRef(0);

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

  const refresh = useCallback(async () => {
    listRequestRef.current += 1;
    const requestId = listRequestRef.current;

    beginLoading();
    setError(null);

    try {
      const payload = unwrapResponse(await getKeywords());

      if (requestId === listRequestRef.current) {
        setKeywords(toKeywordList(payload));
      }
    } catch (err) {
      if (requestId === listRequestRef.current) {
        handleError(err, "Gagal memuat daftar keyword.");
      }
    } finally {
      endLoading();
    }
  }, [beginLoading, endLoading, handleError]);

  // Error diteruskan agar komponen pemanggil dapat mempertahankan isi form.
  const runMutation = useCallback(
    async (mutation, fallbackMessage) => {
      beginLoading();
      setError(null);

      try {
        unwrapResponse(await mutation());
        await refresh();
      } catch (err) {
        handleError(err, fallbackMessage);
        throw err;
      } finally {
        endLoading();
      }
    },
    [beginLoading, endLoading, handleError, refresh],
  );

  const addKeyword = useCallback(
    (data) =>
      runMutation(() => createKeyword(data), "Gagal menambahkan keyword."),
    [runMutation],
  );

  const editKeyword = useCallback(
    (id, data) =>
      runMutation(() => {
        if (!id) {
          throw new Error("ID keyword tidak valid.");
        }
        return updateKeyword(id, data);
      }, "Gagal memperbarui keyword."),
    [runMutation],
  );

  const removeKeyword = useCallback(
    (id) =>
      runMutation(async () => {
        if (!id) {
          throw new Error("ID keyword tidak valid.");
        }

        const response = await deleteKeyword(id);
        unwrapResponse(response);
        setKeywords((current) =>
          current.filter((keyword) => keyword.id !== id),
        );
        return response;
      }, "Gagal menghapus keyword."),
    [runMutation],
  );

  useEffect(() => {
    refresh();
  }, [refresh]);

  return {
    keywords,
    loading,
    error,
    refresh,
    addKeyword,
    editKeyword,
    removeKeyword,
  };
}

export default useKeywords;
