import React, { useState } from "react";
import toast from "react-hot-toast";
import { FileText, Download, Eye, EyeOff, Star } from "lucide-react";
import { generateReport } from "../../services/api";
import clsx from "clsx";

const SCORE_COLOR = (score) => {
  if (score >= 80) return "text-red-400";
  if (score >= 60) return "text-orange-400";
  if (score >= 40) return "text-yellow-400";
  return "text-green-400";
};

const PRIORITY_ZONES = [
  { id: 1, name: "Zone A — Anomalie 1", score: 92, lat: 30.12, lon: -8.45, mineral: "or" },
  { id: 2, name: "Zone B — Anomalie 2", score: 85, lat: 29.87, lon: -7.98, mineral: "cuivre" },
  { id: 3, name: "Zone C — Anomalie 3", score: 78, lat: 30.34, lon: -8.12, mineral: "or" },
  { id: 4, name: "Zone D — Anomalie 4", score: 67, lat: 29.55, lon: -8.67, mineral: "lithium" },
];

export default function ResultsDrawer({ job, layers = [] }) {
  const [visibleLayers, setVisibleLayers] = useState(
    Object.fromEntries(layers.map((l) => [l.id, l.visible !== false]))
  );
  const [generating, setGenerating] = useState(false);
  const [reportUrl, setReportUrl] = useState(null);

  const toggleLayer = (id) =>
    setVisibleLayers((prev) => ({ ...prev, [id]: !prev[id] }));

  const handleGenerateReport = async () => {
    if (!job?.job_id) { toast.error("Aucun job disponible"); return; }
    setGenerating(true);
    try {
      const { data } = await generateReport({
        job_id: job.job_id,
        zone_name: "Anti-Atlas, Maroc",
        mineral_targets: ["gold", "copper"],
        language: "fr",
      });
      setReportUrl(data.download_url);
      toast.success("Rapport PDF généré !");
    } catch (e) {
      toast.error("Erreur: " + (e.response?.data?.detail || e.message));
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="p-4 space-y-4 panel-enter">
      <h2 className="text-base font-semibold text-white flex items-center gap-2">
        <Star className="w-4 h-4 text-accent-500" />
        Résultats & Zones prioritaires
      </h2>

      {/* Layer controls */}
      {layers.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
            Couches carte
          </h3>
          <div className="space-y-1">
            {layers.map((layer) => (
              <div key={layer.id} className="flex items-center justify-between bg-gray-800 rounded px-2 py-1.5">
                <span className="text-sm text-gray-300">{layer.name}</span>
                <button onClick={() => toggleLayer(layer.id)}>
                  {visibleLayers[layer.id]
                    ? <Eye className="w-4 h-4 text-blue-400" />
                    : <EyeOff className="w-4 h-4 text-gray-600" />}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Priority zones */}
      <div>
        <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
          Top zones à explorer
        </h3>
        <div className="space-y-2">
          {PRIORITY_ZONES.map((zone, i) => (
            <div
              key={zone.id}
              className="bg-gray-800 rounded p-2.5 border border-gray-700 hover:border-gray-500 transition-colors cursor-pointer"
            >
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-sm font-medium text-white">
                    #{i + 1} {zone.name}
                  </div>
                  <div className="text-xs text-gray-400">
                    {zone.lat.toFixed(3)}°N, {zone.lon.toFixed(3)}°E — {zone.mineral}
                  </div>
                </div>
                <div className={clsx("text-lg font-bold tabular-nums", SCORE_COLOR(zone.score))}>
                  {zone.score}
                </div>
              </div>
              <div className="mt-1.5 h-1.5 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className={clsx(
                    "h-full rounded-full",
                    zone.score >= 80 ? "bg-red-500" : zone.score >= 60 ? "bg-orange-500" : "bg-yellow-500"
                  )}
                  style={{ width: `${zone.score}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Score legend */}
      <div className="bg-gray-800 rounded p-2 text-xs">
        <div className="font-semibold text-gray-300 mb-1.5">Légende des scores</div>
        <div className="space-y-0.5">
          {[
            { label: "≥ 80 — Priorité haute", color: "text-red-400" },
            { label: "60–80 — Priorité moyenne", color: "text-orange-400" },
            { label: "40–60 — À surveiller", color: "text-yellow-400" },
            { label: "< 40 — Faible potentiel", color: "text-green-400" },
          ].map(({ label, color }) => (
            <div key={label} className={clsx("flex items-center gap-1.5", color)}>
              <div className="w-2 h-2 rounded-full bg-current" />
              {label}
            </div>
          ))}
        </div>
      </div>

      {/* Export */}
      <div className="space-y-2 pt-2 border-t border-gray-700">
        <button
          onClick={handleGenerateReport}
          disabled={generating}
          className="w-full flex items-center justify-center gap-2 bg-primary-700 hover:bg-primary-600 text-white text-sm font-semibold py-2 rounded transition-colors disabled:opacity-50"
        >
          <FileText className="w-4 h-4" />
          {generating ? "Génération…" : "Générer rapport PDF"}
        </button>

        {reportUrl && (
          <a
            href={reportUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="w-full flex items-center justify-center gap-2 bg-green-700 hover:bg-green-600 text-white text-sm font-semibold py-2 rounded transition-colors"
          >
            <Download className="w-4 h-4" />
            Télécharger le rapport
          </a>
        )}
      </div>
    </div>
  );
}
