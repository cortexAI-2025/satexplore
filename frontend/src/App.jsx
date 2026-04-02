import React, { useState } from "react";
import { Toaster } from "react-hot-toast";
import MapView from "./components/Map/MapView";
import WorkflowPanel from "./components/Sidebar/WorkflowPanel";
import AnalysisPanel from "./components/Analysis/AnalysisPanel";
import ResultsDrawer from "./components/Results/ResultsDrawer";
import Header from "./components/Layout/Header";

export default function App() {
  const [bbox, setBbox] = useState(null);           // [minLon, minLat, maxLon, maxLat]
  const [activeJob, setActiveJob] = useState(null); // current analysis job
  const [layers, setLayers] = useState([]);          // map overlay layers
  const [view, setView] = useState("workflow");      // "workflow" | "analysis" | "results"

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-gray-950">
      <Toaster
        position="top-right"
        toastOptions={{ style: { background: "#1e293b", color: "#e2e8f0", border: "1px solid #334155" } }}
      />

      {/* Top bar */}
      <Header view={view} setView={setView} activeJob={activeJob} />

      {/* Main layout */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left sidebar */}
        <aside className="w-80 flex-shrink-0 bg-gray-900 border-r border-gray-700 overflow-y-auto">
          {view === "workflow" && (
            <WorkflowPanel
              bbox={bbox}
              onJobCreated={(job) => { setActiveJob(job); setView("analysis"); }}
            />
          )}
          {view === "analysis" && (
            <AnalysisPanel
              job={activeJob}
              onLayersReady={(newLayers) => setLayers(newLayers)}
              onComplete={() => setView("results")}
            />
          )}
          {view === "results" && (
            <ResultsDrawer job={activeJob} layers={layers} />
          )}
        </aside>

        {/* Map */}
        <main className="flex-1 relative">
          <MapView
            bbox={bbox}
            onBboxChange={setBbox}
            layers={layers}
          />
        </main>
      </div>
    </div>
  );
}
