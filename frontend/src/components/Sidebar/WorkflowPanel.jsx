import React, { useState } from "react";
import toast from "react-hot-toast";
import { Search, Download, ChevronDown, ChevronUp, MapPin } from "lucide-react";
import { searchSentinel, runFullPipeline } from "../../services/api";
import clsx from "clsx";

const MINERAL_OPTIONS = ["gold", "copper", "lithium", "rare_earths"];
const PRESET_ZONES = [
  { name: "Anti-Atlas, Maroc", bbox: [-9.5, 29.0, -6.0, 31.5] },
  { name: "Atacama, Chili",    bbox: [-70.5, -25.0, -67.0, -22.0] },
  { name: "Pilbara, Australie",bbox: [116.0, -23.5, 121.0, -20.0] },
  { name: "Abitibi, Canada",   bbox: [-80.0, 48.0, -76.0, 50.5] },
];

export default function WorkflowPanel({ bbox, onJobCreated }) {
  const [zone, setZone] = useState("");
  const [dates, setDates] = useState({ start: "2024-01-01", end: "2024-06-30" });
  const [cloudCover, setCloudCover] = useState(20);
  const [targets, setTargets] = useState(["gold"]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [step, setStep] = useState(1);
  const [rasterPath, setRasterPath] = useState("/data/satexplore/sentinel/scene.tif");

  const toggleTarget = (t) => setTargets((prev) =>
    prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]
  );

  const applyPreset = (preset) => {
    setZone(preset.name);
  };

  const handleSearch = async () => {
    if (!bbox && !zone) { toast.error("Sélectionnez une zone sur la carte"); return; }
    setLoading(true);
    const bboxToUse = bbox || PRESET_ZONES.find((p) => p.name === zone)?.bbox;
    if (!bboxToUse) { toast.error("Zone invalide"); setLoading(false); return; }

    try {
      const { data } = await searchSentinel({
        bbox: { min_lon: bboxToUse[0], min_lat: bboxToUse[1], max_lon: bboxToUse[2], max_lat: bboxToUse[3] },
        start_date: dates.start,
        end_date: dates.end,
        cloud_cover_max: cloudCover,
      });
      setProducts(data.products || []);
      toast.success(`${data.count} scènes Sentinel trouvées`);
      setStep(2);
    } catch (e) {
      toast.error("Erreur de recherche: " + (e.response?.data?.detail || e.message));
    } finally {
      setLoading(false);
    }
  };

  const handleRunPipeline = async () => {
    setLoading(true);
    const bboxToUse = bbox || PRESET_ZONES.find((p) => p.name === zone)?.bbox;
    try {
      const { data } = await runFullPipeline({
        raster_path: rasterPath,
        mineral_targets: targets,
        run_pca: true,
        run_anomaly: true,
        run_structural: true,
      });
      toast.success("Pipeline lancé avec succès");
      onJobCreated(data);
    } catch (e) {
      toast.error("Erreur pipeline: " + (e.response?.data?.detail || e.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-4 space-y-4 panel-enter">
      <h2 className="text-base font-semibold text-white flex items-center gap-2">
        <MapPin className="w-4 h-4 text-accent-500" />
        Configuration de l'exploration
      </h2>

      {/* Step 1 — Zone selection */}
      <Section title="1. Zone d'étude" active={step >= 1}>
        <label className="block text-xs text-gray-400 mb-1">Zones prédéfinies</label>
        <select
          className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-white"
          value={zone}
          onChange={(e) => applyPreset(PRESET_ZONES.find((p) => p.name === e.target.value) || {})}
        >
          <option value="">-- Choisir une zone --</option>
          {PRESET_ZONES.map((p) => (
            <option key={p.name} value={p.name}>{p.name}</option>
          ))}
        </select>
        <p className="text-xs text-gray-500 mt-1">
          Ou sélectionnez manuellement sur la carte (Alt + glisser)
        </p>
        {bbox && (
          <div className="mt-2 text-xs font-mono text-green-400 bg-gray-800 p-1.5 rounded">
            [{bbox.map((v) => v.toFixed(3)).join(", ")}]
          </div>
        )}
      </Section>

      {/* Step 2 — Date range */}
      <Section title="2. Période d'acquisition" active={step >= 1}>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="block text-xs text-gray-400 mb-1">Début</label>
            <input type="date" value={dates.start}
              onChange={(e) => setDates((d) => ({ ...d, start: e.target.value }))}
              className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">Fin</label>
            <input type="date" value={dates.end}
              onChange={(e) => setDates((d) => ({ ...d, end: e.target.value }))}
              className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1 text-sm text-white"
            />
          </div>
        </div>
        <div className="mt-2">
          <label className="block text-xs text-gray-400 mb-1">
            Couverture nuageuse max: <span className="text-white">{cloudCover}%</span>
          </label>
          <input type="range" min={0} max={100} value={cloudCover}
            onChange={(e) => setCloudCover(Number(e.target.value))}
            className="w-full accent-accent-500"
          />
        </div>
      </Section>

      {/* Step 3 — Targets */}
      <Section title="3. Cibles minérales" active={step >= 1}>
        <div className="flex flex-wrap gap-2">
          {MINERAL_OPTIONS.map((t) => (
            <button
              key={t}
              onClick={() => toggleTarget(t)}
              className={clsx(
                "px-2.5 py-1 rounded-full text-xs font-medium border transition-colors",
                targets.includes(t)
                  ? "bg-accent-500 text-white border-accent-600"
                  : "bg-transparent text-gray-400 border-gray-600 hover:border-gray-400"
              )}
            >
              {t.replace("_", " ")}
            </button>
          ))}
        </div>
      </Section>

      {/* Search button */}
      <button
        onClick={handleSearch}
        disabled={loading}
        className="w-full flex items-center justify-center gap-2 bg-primary-700 hover:bg-primary-600 text-white text-sm font-medium py-2 rounded transition-colors disabled:opacity-50"
      >
        <Search className="w-4 h-4" />
        {loading ? "Recherche..." : "Rechercher les données"}
      </button>

      {/* Products list */}
      {products.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold text-gray-300 mb-2">
            Scènes disponibles ({products.length})
          </h3>
          <div className="space-y-1 max-h-32 overflow-y-auto">
            {products.slice(0, 8).map((p) => (
              <div key={p.id} className="flex justify-between items-center bg-gray-800 rounded px-2 py-1 text-xs">
                <span className="text-gray-300 truncate">{p.title?.slice(0, 30)}…</span>
                <span className="text-gray-500 ml-2">{p.cloud_cover?.toFixed(0)}%☁</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Raster path (dev mode) */}
      <Section title="4. Raster local (dev)" active={step >= 1}>
        <input
          type="text"
          value={rasterPath}
          onChange={(e) => setRasterPath(e.target.value)}
          placeholder="/data/satexplore/sentinel/scene.tif"
          className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-xs text-white font-mono"
        />
      </Section>

      {/* Launch pipeline */}
      <button
        onClick={handleRunPipeline}
        disabled={loading}
        className="w-full flex items-center justify-center gap-2 bg-accent-500 hover:bg-accent-600 text-white text-sm font-semibold py-2.5 rounded transition-colors disabled:opacity-50"
      >
        <Download className="w-4 h-4" />
        {loading ? "Traitement en cours…" : "Lancer l'analyse complète"}
      </button>
    </div>
  );
}

function Section({ title, active, children }) {
  const [open, setOpen] = useState(true);
  return (
    <div className="border border-gray-700 rounded overflow-hidden">
      <button
        className="w-full flex items-center justify-between px-3 py-2 bg-gray-800 text-xs font-semibold text-gray-200 hover:bg-gray-750"
        onClick={() => setOpen((v) => !v)}
      >
        {title}
        {open ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
      </button>
      {open && <div className="p-3 space-y-2">{children}</div>}
    </div>
  );
}
