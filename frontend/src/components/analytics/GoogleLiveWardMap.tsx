"use client";

import React, { useEffect, useState } from "react";
import {
  APIProvider,
  AdvancedMarker,
  InfoWindow,
  Map,
  Pin,
  useAdvancedMarkerRef,
} from "@vis.gl/react-google-maps";
import { KeyRound, Layers, MapPin } from "lucide-react";
import { WardAnalyticsItem } from "@/types/civicpredict";

interface GoogleLiveWardMapProps {
  wards: WardAnalyticsItem[];
  selectedWard?: string;
  onSelectWard?: (wardNumber: string) => void;
  heightClassName?: string;
}

const BHUBANESWAR_CENTER = { lat: 20.2961, lng: 85.8245 };

const WardMarker: React.FC<{
  ward: WardAnalyticsItem;
  isSelected: boolean;
  isOpen: boolean;
  onSelect: () => void;
  onClose: () => void;
}> = ({ ward, isSelected, isOpen, onSelect, onClose }) => {
  const [markerRef, marker] = useAdvancedMarkerRef();
  const isCritical = ward.high_risk_count >= 2;
  const isWarning = !isCritical && ward.high_risk_count >= 1;

  const background = isSelected
    ? "#4F46E5"
    : isCritical
      ? "#E11D48"
      : isWarning
        ? "#D97706"
        : "#059669";

  const borderColor = isSelected
    ? "#312E81"
    : isCritical
      ? "#881337"
      : isWarning
        ? "#78350F"
        : "#064E3B";

  const wardNum = ward.ward_number.replace(/\D+/g, "") || "W";

  return (
    <>
      <AdvancedMarker
        ref={markerRef}
        position={{ lat: ward.latitude, lng: ward.longitude }}
        onClick={onSelect}
        title={`${ward.ward_number} · ${ward.name} (${ward.high_risk_count} High-Risk)`}
        zIndex={isSelected ? 20 : isCritical ? 10 : 1}
      >
        <Pin
          background={background}
          borderColor={borderColor}
          glyphColor="#FFFFFF"
          glyphText={wardNum}
          scale={isSelected ? 1.25 : 1.05}
        />
      </AdvancedMarker>

      {isOpen && marker && (
        <InfoWindow anchor={marker} maxWidth={260} onCloseClick={onClose}>
          <div className="p-1 text-slate-900 font-body flex flex-col gap-1">
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-[11px] font-semibold text-indigo-600">
                {ward.ward_number} · {ward.zone}
              </span>
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold ${
                  isCritical
                    ? "bg-rose-100 text-rose-800"
                    : isWarning
                      ? "bg-amber-100 text-amber-800"
                      : "bg-emerald-100 text-emerald-800"
                }`}
              >
                {ward.high_risk_count} HR
              </span>
            </div>
            <p className="font-semibold text-sm">{ward.name}</p>
            <div className="grid grid-cols-2 gap-2 pt-1 text-[11px] border-t border-slate-200">
              <span>
                Active: <strong className="font-mono">{ward.active_count}</strong>
              </span>
              <span>
                SLA: <strong className="font-mono">{ward.sla_compliance_pct}%</strong>
              </span>
            </div>
          </div>
        </InfoWindow>
      )}
    </>
  );
};

export const GoogleLiveWardMap: React.FC<GoogleLiveWardMapProps> = ({
  wards,
  selectedWard,
  onSelectWard,
  heightClassName = "h-[380px]",
}) => {
  const envKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || "";
  const [apiKey, setApiKey] = useState<string>(envKey);
  const [keyInput, setKeyInput] = useState<string>("");
  const [showKeyInput, setShowKeyInput] = useState<boolean>(false);
  const [mapTypeId, setMapTypeId] = useState<"roadmap" | "satellite" | "hybrid" | "terrain">("roadmap");
  const [openWard, setOpenWard] = useState<string | null>(selectedWard ?? null);

  useEffect(() => {
    if (!envKey && typeof window !== "undefined") {
      const saved = localStorage.getItem("cp_gmaps_key");
      if (saved) setApiKey(saved);
    }
  }, [envKey]);

  useEffect(() => {
    if (selectedWard) setOpenWard(selectedWard);
  }, [selectedWard]);

  const activeWardObj = wards.find((w) => w.ward_number === selectedWard) ?? wards[0];
  const centerLat = activeWardObj?.latitude ?? BHUBANESWAR_CENTER.lat;
  const centerLng = activeWardObj?.longitude ?? BHUBANESWAR_CENTER.lng;

  const handleSaveKey = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = keyInput.trim();
    if (!trimmed) return;
    localStorage.setItem("cp_gmaps_key", trimmed);
    setApiKey(trimmed);
    setShowKeyInput(false);
  };

  if (!apiKey) {
    // Live Google Maps Embed fallback (zero-config, live interactive Google Map)
    const embedUrl = `https://maps.google.com/maps?q=${centerLat},${centerLng}&z=13&output=embed`;
    return (
      <div className="flex flex-col gap-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-2 text-slate-600">
            <MapPin className="w-3.5 h-3.5 text-indigo-600" />
            <span>
              Google Live Map ·{" "}
              <strong className="text-slate-900">
                {activeWardObj ? `${activeWardObj.ward_number} (${activeWardObj.name})` : "Bhubaneswar"}
              </strong>
            </span>
          </div>
          <button
            type="button"
            onClick={() => setShowKeyInput(!showKeyInput)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 font-medium cursor-pointer"
          >
            <KeyRound className="w-3 h-3 text-indigo-600" />
            {showKeyInput ? "Hide API Key" : "Add JS API Key for Risk Pins"}
          </button>
        </div>

        {showKeyInput && (
          <form onSubmit={handleSaveKey} className="flex gap-2">
            <input
              type="text"
              placeholder="Paste NEXT_PUBLIC_GOOGLE_MAPS_API_KEY..."
              value={keyInput}
              onChange={(e) => setKeyInput(e.target.value)}
              className="flex-1 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-mono"
            />
            <button
              type="submit"
              className="px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-semibold cursor-pointer"
            >
              Activate
            </button>
          </form>
        )}

        <div className={`w-full ${heightClassName} rounded-xl border border-slate-200 overflow-hidden bg-slate-100`}>
          <iframe
            title="Google Live Map — Bhubaneswar Wards"
            src={embedUrl}
            className="w-full h-full border-0"
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
          />
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-3 text-slate-600">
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

        <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-100 p-0.5">
          <Layers className="w-3.5 h-3.5 text-slate-500 mx-1" />
          {(["roadmap", "satellite", "hybrid", "terrain"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setMapTypeId(mode)}
              className={`px-2 py-1 rounded-md text-[11px] capitalize font-medium cursor-pointer transition-colors ${
                mapTypeId === mode ? "bg-white text-indigo-600 shadow-2xs" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {mode}
            </button>
          ))}
        </div>
      </div>

      <div className={`w-full ${heightClassName} rounded-xl border border-slate-200 overflow-hidden`}>
        <APIProvider apiKey={apiKey}>
          <Map
            mapId="DEMO_MAP_ID"
            defaultCenter={BHUBANESWAR_CENTER}
            defaultZoom={12}
            mapTypeId={mapTypeId}
            gestureHandling="greedy"
            streetViewControl={false}
            mapTypeControl={false}
            style={{ width: "100%", height: "100%" }}
          >
            {wards.map((w) => (
              <WardMarker
                key={w.ward_number}
                ward={w}
                isSelected={selectedWard === w.ward_number}
                isOpen={openWard === w.ward_number}
                onSelect={() => {
                  setOpenWard(w.ward_number);
                  if (onSelectWard) onSelectWard(w.ward_number);
                }}
                onClose={() => setOpenWard(null)}
              />
            ))}
          </Map>
        </APIProvider>
      </div>
    </div>
  );
};
