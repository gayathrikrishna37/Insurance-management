import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../services/api";

// Loads data from an API function and tracks loading / error state.
// Usage: const { data, loading, error, reload } = useFetch(getPolicies);
export default function useFetch(fetchFn) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setData(await fetchFn());
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [fetchFn]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { data, loading, error, reload };
}
