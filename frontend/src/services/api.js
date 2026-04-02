import axios from "axios";

/**
 * Detect if running inside a Capacitor WebView (APK) or a browser.
 * In APK mode, the dev proxy is unavailable — point directly to the server.
 */
const isCapacitor = typeof window !== "undefined" && window.Capacitor?.isNativePlatform?.();

// Override via localStorage in the APK settings screen
const savedBase = typeof localStorage !== "undefined"
  ? localStorage.getItem("satexplore_api_url")
  : null;

const BASE_URL = savedBase
  ?? (isCapacitor ? "http://192.168.1.100:8000" : "")   // ← change IP to your server
  ?? "";

const api = axios.create({
  baseURL: BASE_URL ? `${BASE_URL}/api` : "/api",
  timeout: 300_000,
});

// ── Ingestion ─────────────────────────────────────────────────────────────────
export const searchSentinel  = (p) => api.post("/ingestion/sentinel/search",   p);
export const downloadSentinel= (p) => api.post("/ingestion/sentinel/download", p);
export const downloadLandsat = (p) => api.post("/ingestion/landsat/download",  p);
export const getIngestionJob = (id) => api.get(`/ingestion/jobs/${id}`);

// ── Analysis ──────────────────────────────────────────────────────────────────
export const runFullPipeline      = (p) => api.post("/analysis/full-pipeline",      p);
export const runSpectralIndices   = (p) => api.post("/analysis/spectral-indices",   p);
export const runPCA               = (p) => api.post("/analysis/pca",               p);
export const runAnomalyDetection  = (p) => api.post("/analysis/anomaly-detection", p);
export const runStructural        = (p) => api.post("/analysis/structural",        p);
export const runProspectivity     = (p) => api.post("/analysis/prospectivity",     p);

// ── ML ────────────────────────────────────────────────────────────────────────
export const trainModel  = (p)  => api.post("/ml/train",   p);
export const predictModel= (p)  => api.post("/ml/predict", p);
export const clusterRaster=(p)  => api.post("/ml/cluster", p);
export const listModels  = ()   => api.get("/ml/models");

// ── Reports ───────────────────────────────────────────────────────────────────
export const generateReport = (p) => api.post("/reports/generate", p);

// ── Jobs ──────────────────────────────────────────────────────────────────────
export const listJobOutputs = (id) => api.get(`/jobs/outputs/${id}`);
export const listJobs       = ()   => api.get("/jobs/list");

// ── Settings helper (APK) ─────────────────────────────────────────────────────
export const setApiBaseUrl = (url) => {
  localStorage.setItem("satexplore_api_url", url.replace(/\/$/, ""));
  window.location.reload();
};

export default api;
