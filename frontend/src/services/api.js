import axios from "axios";

const api = axios.create({ baseURL: "/api", timeout: 300_000 });

// ── Ingestion ─────────────────────────────────────────────────────────────────
export const searchSentinel = (params) => api.post("/ingestion/sentinel/search", params);
export const downloadSentinel = (params) => api.post("/ingestion/sentinel/download", params);
export const downloadLandsat = (params) => api.post("/ingestion/landsat/download", params);
export const getIngestionJob = (jobId) => api.get(`/ingestion/jobs/${jobId}`);

// ── Analysis ──────────────────────────────────────────────────────────────────
export const runFullPipeline = (params) => api.post("/analysis/full-pipeline", params);
export const runSpectralIndices = (params) => api.post("/analysis/spectral-indices", params);
export const runPCA = (params) => api.post("/analysis/pca", params);
export const runAnomalyDetection = (params) => api.post("/analysis/anomaly-detection", params);
export const runStructural = (params) => api.post("/analysis/structural", params);
export const runProspectivity = (params) => api.post("/analysis/prospectivity", params);

// ── ML ────────────────────────────────────────────────────────────────────────
export const trainModel = (params) => api.post("/ml/train", params);
export const predictModel = (params) => api.post("/ml/predict", params);
export const clusterRaster = (params) => api.post("/ml/cluster", params);
export const listModels = () => api.get("/ml/models");

// ── Reports ───────────────────────────────────────────────────────────────────
export const generateReport = (params) => api.post("/reports/generate", params);

// ── Jobs ──────────────────────────────────────────────────────────────────────
export const listJobOutputs = (jobId) => api.get(`/jobs/outputs/${jobId}`);
export const listJobs = () => api.get("/jobs/list");

export default api;
