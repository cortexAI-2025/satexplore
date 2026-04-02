import React, { useRef, useCallback } from "react";
import {
  MapContainer, TileLayer, Rectangle, useMapEvents,
  LayersControl, ImageOverlay, Tooltip,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

const { BaseLayer, Overlay } = LayersControl;

// Basemaps
const BASEMAPS = {
  "Satellite (Esri)": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
  "OSM Topo":         "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
  "OpenStreetMap":    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
};

// Interactive bounding-box selector
function BBoxSelector({ onBboxChange }) {
  const startRef = useRef(null);
  const isDragging = useRef(false);
  const [rect, setRect] = React.useState(null);

  useMapEvents({
    mousedown(e) {
      if (!e.originalEvent.altKey) return;
      startRef.current = e.latlng;
      isDragging.current = true;
    },
    mousemove(e) {
      if (!isDragging.current || !startRef.current) return;
      setRect([
        [startRef.current.lat, startRef.current.lng],
        [e.latlng.lat, e.latlng.lng],
      ]);
    },
    mouseup(e) {
      if (!isDragging.current) return;
      isDragging.current = false;
      if (startRef.current) {
        const s = startRef.current;
        const minLon = Math.min(s.lng, e.latlng.lng);
        const maxLon = Math.max(s.lng, e.latlng.lng);
        const minLat = Math.min(s.lat, e.latlng.lat);
        const maxLat = Math.max(s.lat, e.latlng.lat);
        onBboxChange([minLon, minLat, maxLon, maxLat]);
      }
    },
  });

  return rect ? (
    <Rectangle bounds={rect} pathOptions={{ color: "#e8a020", weight: 2, fillOpacity: 0.08 }}>
      <Tooltip sticky>Zone sélectionnée</Tooltip>
    </Rectangle>
  ) : null;
}

// Overlay layer renderer
function AnalysisLayer({ layer }) {
  if (!layer.url || !layer.bounds) return null;
  return (
    <ImageOverlay
      url={layer.url}
      bounds={layer.bounds}
      opacity={layer.opacity ?? 0.7}
    />
  );
}

export default function MapView({ bbox, onBboxChange, layers = [] }) {
  const center = bbox
    ? [(bbox[1] + bbox[3]) / 2, (bbox[0] + bbox[2]) / 2]
    : [29.5, -8.5]; // Anti-Atlas, Maroc default

  return (
    <div className="w-full h-full relative">
      {/* Help hint */}
      <div className="absolute top-2 right-2 z-[1000] bg-gray-900/80 text-xs text-gray-400 px-2 py-1 rounded">
        Alt + glisser pour sélectionner une zone
      </div>

      <MapContainer
        center={center}
        zoom={7}
        className="w-full h-full"
        style={{ background: "#0f2335" }}
      >
        <LayersControl position="topright">
          {Object.entries(BASEMAPS).map(([name, url], i) => (
            <BaseLayer key={name} checked={i === 0} name={name}>
              <TileLayer
                url={url}
                attribution="© Esri / OSM contributors"
                maxZoom={18}
              />
            </BaseLayer>
          ))}

          {/* Analysis overlay layers */}
          {layers.map((layer) => (
            <Overlay key={layer.id} name={layer.name} checked={layer.visible !== false}>
              <AnalysisLayer layer={layer} />
            </Overlay>
          ))}
        </LayersControl>

        {/* BBox selector */}
        <BBoxSelector onBboxChange={onBboxChange} />

        {/* Show selected bbox */}
        {bbox && (
          <Rectangle
            bounds={[[bbox[1], bbox[0]], [bbox[3], bbox[2]]]}
            pathOptions={{ color: "#3a6bc4", weight: 2, fillOpacity: 0.05, dashArray: "6 3" }}
          />
        )}
      </MapContainer>

      {/* Prospectivity legend */}
      {layers.some((l) => l.type === "prospectivity") && (
        <div className="absolute bottom-8 left-4 z-[1000] bg-gray-900/90 rounded p-2 text-xs text-gray-300">
          <div className="mb-1 font-semibold text-white">Prospectivité</div>
          <div className="legend-gradient w-32 h-3 rounded mb-1" />
          <div className="flex justify-between">
            <span>Faible</span>
            <span>Moyen</span>
            <span>Élevé</span>
          </div>
        </div>
      )}
    </div>
  );
}
