import { useEffect, useState } from "react";
import api from "../services/api";
import { errorMessage } from "../utils/errors";

export function useResource(path, params = {}) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const query = JSON.stringify(params);
  useEffect(() => {
    let active = true;
    setLoading(true); setError("");
    if (!path) { setData(null); setLoading(false); return; }
    api.get(path, { params: JSON.parse(query) }).then((response) => {
      if (!active) return;
      setData(Array.isArray(response.data) ? { items: response.data, total: Number(response.headers["x-total-count"] || response.data.length) } : response.data);
    }).catch((e) => { if (active) setError(errorMessage(e)); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [path, query, revision]);
  return { data, error, loading, reload: () => setRevision((v) => v + 1) };
}
