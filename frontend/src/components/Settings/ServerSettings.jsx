import React, { useState } from "react";
import { Server, Save, Wifi } from "lucide-react";
import { setApiBaseUrl } from "../../services/api";
import toast from "react-hot-toast";

export default function ServerSettings() {
  const saved = localStorage.getItem("satexplore_api_url") || "";
  const [url, setUrl] = useState(saved);
  const [testing, setTesting] = useState(false);

  const testConnection = async () => {
    setTesting(true);
    try {
      const res = await fetch(`${url}/api/health`, { signal: AbortSignal.timeout(5000) });
      const data = await res.json();
      toast.success(`Connecté ! Version: ${data.version}`);
    } catch {
      toast.error("Impossible de joindre le serveur");
    } finally {
      setTesting(false);
    }
  };

  const save = () => {
    if (!url) { toast.error("URL invalide"); return; }
    setApiBaseUrl(url);
  };

  return (
    <div className="p-4 space-y-4">
      <h2 className="text-base font-semibold text-white flex items-center gap-2">
        <Server className="w-4 h-4 text-accent-500" />
        Connexion au serveur
      </h2>

      <div>
        <label className="block text-xs text-gray-400 mb-1">URL de l'API SatExplore</label>
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="http://192.168.1.100:8000"
          className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-white font-mono"
        />
        <p className="text-xs text-gray-500 mt-1">
          Adresse IP du serveur sur votre réseau local
        </p>
      </div>

      <div className="flex gap-2">
        <button
          onClick={testConnection}
          disabled={testing || !url}
          className="flex-1 flex items-center justify-center gap-1.5 bg-gray-700 hover:bg-gray-600 text-white text-sm py-2 rounded transition-colors disabled:opacity-50"
        >
          <Wifi className="w-4 h-4" />
          {testing ? "Test…" : "Tester"}
        </button>
        <button
          onClick={save}
          disabled={!url}
          className="flex-1 flex items-center justify-center gap-1.5 bg-primary-700 hover:bg-primary-600 text-white text-sm py-2 rounded transition-colors disabled:opacity-50"
        >
          <Save className="w-4 h-4" />
          Enregistrer
        </button>
      </div>
    </div>
  );
}
