import { useState, useRef, useEffect } from "react";
import { Shield } from "lucide-react";
import "./App.css";
import AnalyzerForm from "./components/AnalyzerForm";
import ResultCard from "./components/ResultCard";
import HistoryPanel from "./components/HistoryPanel";
import Spinner from "./components/Spinner";
import HealthBadge from "./components/HealthBadge";
import useLocalStorage from "./hooks/useLocalStorage";
import {
  analyzeEmail, analyzeUrl, getErrorMessage, isCancelled, setRetryListener,
} from "./services/api";

const MAX_HISTORY = 20;

function App() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [retryInfo, setRetryInfo] = useState("");
  const [history, setHistory] = useLocalStorage("phishy-history", []);

  // useRef holds a value that survives re-renders WITHOUT causing one
  const abortRef = useRef(null);

  // Subscribe to retry events once; abort any in-flight request on unmount
  useEffect(() => {
    setRetryListener((attempt, max) =>
      setRetryInfo(`Server is slow or waking up… retry ${attempt}/${max}`)
    );
    return () => {
      setRetryListener(null);
      abortRef.current?.abort();
    };
  }, []);

  async function handleAnalyze({ mode, ...payload }) {
    abortRef.current?.abort();               // cancel any previous request
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError("");
    setRetryInfo("");
    setResult(null);

    try {
      const data =
        mode === "url"
          ? await analyzeUrl(payload.url, controller.signal)
          : await analyzeEmail(payload, controller.signal);
      setResult(data);

      const entry = {
        id: Date.now(),
        time: new Date().toISOString(),
        mode,
        preview: (mode === "url" ? payload.url : payload.text).slice(0, 60),
        result: data,
      };
      setHistory((prev) => [entry, ...prev].slice(0, MAX_HISTORY));
    } catch (err) {
      if (!isCancelled(err)) setError(getErrorMessage(err)); // cancel isn't an error
    } finally {
      // Only the latest request is allowed to end the loading state
      if (abortRef.current === controller) {
        setLoading(false);
        setRetryInfo("");
      }
    }
  }

  function handleCancel() {
    abortRef.current?.abort();
    setLoading(false);
    setRetryInfo("");
  }

  return (
    <div className="container">
      <header className="header">
        <div className="brand">
          <Shield size={28} />
          <h1>Phishy</h1>
        </div>
        <p>AI-powered phishing detection</p>
        <HealthBadge />
      </header>

      <div className="layout">
        <main>
          <AnalyzerForm onSubmit={handleAnalyze} loading={loading} />

          {loading && (
            <div className="card center">
              <Spinner />
              {retryInfo && <p className="hint">{retryInfo}</p>}
              <button type="button" className="icon-btn cancel" onClick={handleCancel}>
                Cancel
              </button>
            </div>
          )}

          {error && <div className="card error-card">❌ {error}</div>}
          {result && <ResultCard result={result} />}
        </main>

        <HistoryPanel
          history={history}
          onSelect={(entry) => setResult(entry.result)}
          onClear={() => setHistory([])}
        />
      </div>
    </div>
  );
}

export default App;