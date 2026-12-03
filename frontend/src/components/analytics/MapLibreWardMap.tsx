"use client";

import React, { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { WardAnalyticsItem } from "@/types/civicpredict";

interface MapLibreWardMapProps {
  wards: WardAnalyticsItem[];
  selectedWard?: string;
  onSelectWard?: (wardNumber: string) => void;
  heightClassName?: string;
}

export const MapLibreWardMap: React.FC<MapLibreWardMapProps> = ({
  wards,
  selectedWard,
  onSelectWard,
  heightClassName = "h-[380px]",
}) => {
  const mapContainer = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);

  useEffect(() => {
    if (!mapContainer.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: mapContainer.current,
      style: {
        version: 8,
        sources: {
          "carto-light": {
            type: "raster",
            tiles: [
              "https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png",
              "https://b.basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png",
            ],
            tileSize: 256,
            attribution: "&copy; OpenStreetMap contributors &copy; CARTO",
          },
        },
        layers: [
          {
            id: "carto-light-layer",
            type: "raster",
            source: "carto-light",
            minzoom: 0,
            maxzoom: 19,
          },
        ],
      },
      center: [85.8245, 20.2961], // Bhubaneswar Center
      zoom: 11.6,
    });

    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    // Clear previous markers
    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    wards.forEach((w) => {
      if (!Number.isFinite(w.longitude) || !Number.isFinite(w.latitude)) {
        return;
      }
      const isSelected = selectedWard === w.ward_number;
      const isCritical = w.high_risk_count >= 2;
      const isWarning = !isCritical && w.high_risk_count >= 1;

      const color = isSelected
        ? "#2563EB"
        : isCritical
          ? "#B91C1C"
          : isWarning
            ? "#B45309"
            : "#15803D";

      const el = document.createElement("div");
      el.className = "cursor-pointer flex items-center justify-center rounded-full border-2 border-white shadow-md font-mono text-[10px] font-bold text-white transition-transform hover:scale-110";
      el.style.width = isSelected ? "32px" : "26px";
      el.style.height = isSelected ? "32px" : "26px";
      el.style.backgroundColor = color;
      el.innerText = w.ward_number.replace(/\D+/g, "") || "W";

      const popupHtml = `
        <div style="font-family: sans-serif; min-width: 180px; color: #0F172A;">
          <div style="font-size: 11px; font-weight: 600; color: #2563EB;">${w.ward_number} · ${w.zone}</div>
          <div style="font-size: 13px; font-weight: 700; margin: 2px 0;">${w.name}</div>
          <div style="font-size: 11px; color: #475569; margin-top: 4px;">
            Active: <strong>${w.active_count}</strong> · High-Risk: <strong style="color:#B91C1C;">${w.high_risk_count}</strong><br/>
            SLA Compliance: <strong>${w.sla_compliance_pct}%</strong>
          </div>
        </div>
      `;

      const popup = new maplibregl.Popup({ offset: 20 }).setHTML(popupHtml);

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([w.longitude, w.latitude])
        .setPopup(popup)
        .addTo(map);

      el.addEventListener("click", () => {
        if (onSelectWard) onSelectWard(w.ward_number);
      });

      markersRef.current.push(marker);
    });
  }, [wards, selectedWard, onSelectWard]);

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-4 text-label-sm text-light-on-surface-variant">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-critical" /> High Risk (&ge;2 HR)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-warning" /> Elevated (1 HR)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-success" /> Normal (0 HR)
        </span>
      </div>
      <div
        ref={mapContainer}
        className={`w-full ${heightClassName} rounded border border-light-outline-variant overflow-hidden bg-light-surface-container-low`}
      />
    </div>
  );
};
