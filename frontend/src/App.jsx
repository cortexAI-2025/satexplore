import React, { useState } from "react";
import { Toaster } from "react-hot-toast";
import MapView from "./components/Map/MapView";
import WorkflowPanel from "./components/Sidebar/WorkflowPanel";
import AnalysisPanel from "./components/Analysis/AnalysisPanel";
import ResultsDrawer from "./components/Results/ResultsDrawer";
import ServerSettings from "./components/Settings/ServerSettings";
import Header from "./components/Layout/Header";

export default function App() {
  const [bbox, setBbox] = useState(null);
  const [activeJob, setActiveJob] = useState(null);
  const [layers, setLayers] = useState([]);
  const [view, setView] = useState("workflow");

  const renderSidebar = () => {
    switch (view) {
      case "workflow":
        return (
          <WorkflowPanel
            bbox={bbox}
            onJobCreated={(job) => { setActiveJob(job); setView("analysis"); }}
          />
        );
      case "analysis":
        return (
          <AnalysisPanel
            job={activeJob}
            onLayersReady={setLayers}
            onComplete={() => setView("results")}
          />
        );
      case "results":
        return <ResultsDrawer job={activeJob} layers={layers} />;
      case "settings":
        return <ServerSettings />;
      default:
        return null;
    }
  };

  // Hide map on settings screen (no need for it)
  const showMap = view !== "settings";

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-gray-950">
      <Toaster
        position="top-right"
        toastOptions={{
          style: { background: "#1e293b", color: "#e2e8f0", border: "1px solid #334155" },
        }}
      />

      <Header view={view} setView={setView} activeJob={activeJob} />

      <div className="flex flex-1 overflow-hidden">
        {/* Left sidebar */}
        <aside className="w-80 flex-shrink-0 bg-gray-900 border-r border-gray-700 overflow-y-auto">
          {renderSidebar()}
        </aside>

        {/* Map (hidden on settings) */}
        {showMap && (
          <main className="flex-1 relative">
            <MapView bbox={bbox} onBboxChange={setBbox} layers={layers} />
          </main>
        )}

        {/* Full-width settings panel */}
        {!showMap && (
          <main className="flex-1 bg-gray-950 flex items-center justify-center">
            <div className="text-gray-500 text-sm">
              Configurez l'URL du serveur pour connecter l'APK au backend SatExplore.
            </div>
          </main>
        )}
      </div>
    </div>
  );
}
