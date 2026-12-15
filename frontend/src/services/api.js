import axios from "axios";

const client = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
  timeout: 20000,
  headers: { "Content-Type": "application/json" },
});

// ─── Retry configuration ───
const MAX_RETRIES = 2;
const RETRYABLE_STATUS = [502, 503, 504];
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// The UI can subscribe to retry events to show "retrying…" messages.
let retryListener = null;
export function setRetryListener(fn) {
  retryListener = fn;
}

// ─── Response interceptor: runs on every failed response ───
client.interceptors.response.use(
  (response) => response, // success: pass through untouched
  async (error) => {
    const config = error.config;

    // Never retry cancelled requests or errors with no config
    if (!config || axios.isCancel(error)) return Promise.reject(error);

    config.__retryCount = config.__retryCount || 0;

    // No response = network error or timeout. Otherwise only some statuses.
    const status = error.response?.status;
    const retryable = !error.response || RETRYABLE_STATUS.includes(status);

    if (!retryable || config.__retryCount >= MAX_RETRIES) {
      return Promise.reject(error);
    }

    config.__retryCount += 1;

    // Exponential backoff + jitter: ~1s, ~2s
    const delay = 1000 * 2 ** (config.__retryCount - 1) + Math.random() * 300;
    if (retryListener) retryListener(config.__retryCount, MAX_RETRIES);

    await sleep(delay);

    // The user may have cancelled while we were waiting
    if (config.signal?.aborted) return Promise.reject(error);

    return client(config); // send the same request again
  }
);

// ─── API functions (each accepts an optional AbortSignal) ───
export async function checkHealth() {
  const { data } = await client.get("/health");
  return data;
}

export async function analyzeEmail(payload, signal) {
  const { data } = await client.post("/predict", payload, { signal });
  return data;
}

export async function analyzeUrl(url, signal) {
  const { data } = await client.post("/url", { url }, { signal });
  return data;
}

export function isCancelled(err) {
  return axios.isCancel(err);
}

// ─── One readable message for every failure type ───
export function getErrorMessage(err) {
  if (err.response) {
    const { status, data } = err.response;
    const detail = data?.detail;

    if (status === 422 || status === 400) {
      if (Array.isArray(detail)) return detail.map((d) => d.msg).join("; ");
      if (typeof detail === "string") return detail;
      return "The server rejected that input.";
    }
    if (status === 429) return "Too many requests. Please wait a moment.";
    if (status === 503) return "The service is starting up or the model isn't loaded. Try again shortly.";
    if (status >= 500) return "Something went wrong on the server. Please try again.";
    return typeof detail === "string" ? detail : `Request failed (${status}).`;
  }
  if (err.code === "ECONNABORTED") return "The request timed out. Please try again.";
  return "Cannot reach the server. Check your connection and that the backend is running.";
}