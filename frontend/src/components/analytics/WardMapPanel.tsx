"use client";

import React, { useState } from "react";
import { Globe, Map as MapIcon } from "lucide-react";
import { GoogleLiveWardMap } from "@/components/analytics/GoogleLiveWardMap";
import { MapLibreWardMap } from "@/components/analytics/MapLibreWardMap";
import { WardAnalyticsItem } from "@/types/civicpredict";

interface WardMapPanelProps {
  wards: WardAnalyticsItem[];
  selectedWard?: string;
  onSelectWard?: (wardNumber: string) => void;
  heightClassName?: string;
}

export const WardMapPanel: React.FC<WardMapPanelProps> = (props) => {
  const [provider, setProvider] = useState<"google" | "maplibre">("google");

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-end">
        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setProvider("google")}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md font-medium transition-colors cursor-pointer ${
              provider === "google"
                ? "bg-white text-indigo-600 shadow-2xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <Globe className="w-3.5 h-3.5" />
            Google Live Map
          </button>
          <button
            type="button"
            onClick={() => setProvider("maplibre")}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md font-medium transition-colors cursor-pointer ${
              provider === "maplibre"
                ? "bg-white text-indigo-600 shadow-2xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <MapIcon className="w-3.5 h-3.5" />
            MapLibre GIS
          </button>
        </div>
      </div>

      {provider === "google" ? (
        <GoogleLiveWardMap {...props} />
      ) : (
        <MapLibreWardMap {...props} />
      )}
    </div>
  );
};
