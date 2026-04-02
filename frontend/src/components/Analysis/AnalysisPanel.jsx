import React, { useState, useEffect } from "react";
import toast from "react-hot-toast";
import { CheckCircle, Circle, Loader, AlertCircle, ChevronRight } from "lucide-react";
import clsx from "clsx";
import { runSpectralIndices, runPCA, runAnomalyDetection, runStructural, runProspectivity } from "../../services/api";

const STEPS = [
  { id: "indices",     label: "Indices spectraux",     desc: "Clay, Iron, Silica, ALOH…" },
  { id: "pca",         label: "PCA / ICA",              desc: "Analyse en composantes principales" },
  { id: "anomaly",     label: "Anomalies spectrales",   desc: "Détecteur RX (Mahalanobis)" },
  { id: "structural",  label: "Analyse structurale",    desc: "Linéaments, failles, densité" },
  { id: "prospectivity", label: "Score de prospectivité", desc: "Fusion multi-critères" },
];

const STATUS_ICON = {
  todo:    <Circle className="w-4 h-4 text-gray-600" />,
  running: <Loader className="w-4 h-4 text-accent-500 animate-spin" />,
  done:    <CheckCircle className="w-4 h-4 text-green-400" />,
  error:   <AlertCircle className="w-4 h-4 text-red-400" />,
};

export default function AnalysisPanel({ job, onLayersReady, onComplete }) {
  const [statuses, setStatuses] = useState(
    Object.fromEntries(STEPS.map((s) => [s.id, "todo"]))
  );
  const [results, setResults] = useState({});
  const [autoRun, setAutoRun] = useState(false);

  const rasterPath = job?.steps?.preprocessing?.normalized
    || job?.raster_path
    || "/data/satexplore/sentinel/scene.tif";

  const setStatus = (id, status) =>
    setStatuses((prev) => ({ ...prev, [id]: status }));

  const runStep = async (id) => {
    setStatus(id, "running");
    try {
      let res;
      switch (id) {
        case "indices":
          res = await runSpectralIndices({ raster_path: rasterPath, mineral_targets: ["gold", "copper", "lithium"] });
          break;
        case "pca":
          res = await runPCA({ raster_path: rasterPath });
          break;
        case "anomaly":
          res = await runAnomalyDetection({ raster_path: rasterPath });
          break;
        case "structural":
          res = await runStructural({ raster_path: rasterPath });
          break;
        case "prospectivity":
          res = await runProspectivity({
            spectral_anomaly_path: results.anomaly?.anomaly_map || rasterPath,
            structural_path: results.structural?.lineament_density,
            mineral_target: "gold",
          });
          break;
      }
      setResults((prev) => ({ ...prev, [id]: res.data }));
      setStatus(id, "done");
      toast.success(`${id} — terminé`);

      // Build map layers for prospectivity
      if (id === "prospectivity" && res.data?.prospectivity_score) {
        onLayersReady([
          {
            id: "prospectivity",
            name: "Score de prospectivité",
            type: "prospectivity",
            url: `/outputs/${res.data.job_id}/prospectivity/prospectivity_score.tif`,
            visible: true,
            opacity: 0.75,
          },
          {
            id: "anomaly",
            name: "Anomalies spectrales",
            type: "anomaly",
            url: `/outputs/${results.anomaly?.job_id}/anomaly_score.tif`,
            visible: false,
            opacity: 0.65,
          },
        ]);
        onComplete();
      }
    } catch (e) {
      setStatus(id, "error");
      toast.error(`Erreur ${id}: ${e.response?.data?.detail || e.message}`);
    }
  };

  const runAll = async () => {
    for (const step of STEPS) {
      if (statuses[step.id] !== "done") {
        await runStep(step.id);
      }
    }
  };

  // If job has full pipeline results already, populate
  useEffect(() => {
    if (job?.steps) {
      const newStatuses = { ...statuses };
      if (job.steps.spectral_indices) { newStatuses.indices = "done"; }
      if (job.steps.pca) { newStatuses.pca = "done"; }
      if (job.steps.anomaly_detection) { newStatuses.anomaly = "done"; }
      if (job.steps.structural) { newStatuses.structural = "done"; }
      if (job.steps.prospectivity) { newStatuses.prospectivity = "done"; }
      setStatuses(newStatuses);
      setResults({
        indices: job.steps.spectral_indices,
        pca: job.steps.pca,
        anomaly: job.steps.anomaly_detection,
        structural: job.steps.structural,
        prospectivity: job.steps.prospectivity,
      });
    }
  }, [job]);

  return (
    <div className="p-4 space-y-4 panel-enter">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-white">Analyse en cours</h2>
        {job?.job_id && (
          <span className="text-xs font-mono text-gray-500">{job.job_id.slice(0, 8)}</span>
        )}
      </div>

      {/* Step list */}
      <div className="space-y-2">
        {STEPS.map((step) => {
          const status = statuses[step.id];
          return (
            <div
              key={step.id}
              className={clsx(
                "flex items-center gap-3 p-3 rounded border transition-colors",
                status === "done"    && "border-green-800 bg-green-950/30",
                status === "running" && "border-accent-600 bg-accent-950/30",
                status === "error"   && "border-red-800 bg-red-950/30",
                status === "todo"    && "border-gray-700 bg-gray-800/50",
              )}
            >
              {STATUS_ICON[status]}
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium text-white">{step.label}</div>
                <div className="text-xs text-gray-400">{step.desc}</div>
              </div>
              {status === "todo" && (
                <button
                  onClick={() => runStep(step.id)}
                  className="p-1 rounded hover:bg-gray-700 text-gray-400 hover:text-white transition-colors"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              )}
            </div>
          );
        })}
      </div>

      {/* Stats summary */}
      {results.anomaly && (
        <div className="bg-gray-800 rounded p-3 text-xs space-y-1">
          <div className="font-semibold text-gray-300">Résumé anomalies</div>
          <div className="flex justify-between text-gray-400">
            <span>Pixels anomaux:</span>
            <span className="text-white">{results.anomaly.anomalous_pixel_pct?.toFixed(2)}%</span>
          </div>
          {results.prospectivity?.statistics && (
            <>
              <div className="flex justify-between text-gray-400">
                <span>Score max:</span>
                <span className="text-accent-400">{results.prospectivity.statistics.max_score?.toFixed(1)}/100</span>
              </div>
              <div className="flex justify-between text-gray-400">
                <span>Zones prioritaires:</span>
                <span className="text-red-400">{results.prospectivity.statistics.high_priority_pct?.toFixed(1)}%</span>
              </div>
            </>
          )}
        </div>
      )}

      {/* Run all button */}
      <button
        onClick={runAll}
        className="w-full bg-primary-700 hover:bg-primary-600 text-white text-sm font-semibold py-2 rounded transition-colors"
      >
        Exécuter toutes les étapes
      </button>
    </div>
  );
}
