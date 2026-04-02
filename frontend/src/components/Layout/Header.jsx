import React from "react";
import { Satellite, Map, BarChart3, FileText, Settings } from "lucide-react";
import clsx from "clsx";

const NAV = [
  { id: "workflow",  label: "Workflow",  icon: Map },
  { id: "analysis",  label: "Analyse",   icon: BarChart3 },
  { id: "results",   label: "Résultats", icon: FileText },
  { id: "settings",  label: "Serveur",   icon: Settings },
];

export default function Header({ view, setView, activeJob }) {
  return (
    <header className="flex items-center justify-between px-4 py-2 bg-gray-900 border-b border-gray-700 z-50">
      {/* Brand */}
      <div className="flex items-center gap-2">
        <Satellite className="w-6 h-6 text-accent-500" strokeWidth={1.5} />
        <span className="text-lg font-bold text-white tracking-tight">
          Sat<span className="text-accent-500">Explore</span>
        </span>
        <span className="ml-2 text-xs text-gray-500 font-mono">v1.0</span>
      </div>

      {/* Nav tabs */}
      <nav className="flex gap-1">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setView(id)}
            className={clsx(
              "flex items-center gap-1.5 px-3 py-1.5 rounded text-sm font-medium transition-colors",
              view === id
                ? "bg-primary-700 text-white"
                : "text-gray-400 hover:text-white hover:bg-gray-800"
            )}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </nav>

      {/* Job status */}
      <div className="text-xs font-mono text-gray-500">
        {activeJob ? (
          <span className="text-green-400">Job: {activeJob.job_id?.slice(0, 8)}…</span>
        ) : (
          <span>Aucun job actif</span>
        )}
      </div>
    </header>
  );
}
