"use client";

import React from "react";
import { MapLibreWardMap } from "@/components/analytics/MapLibreWardMap";
import { WardAnalyticsItem } from "@/types/civicpredict";

interface WardMapPanelProps {
  wards: WardAnalyticsItem[];
  selectedWard?: string;
  onSelectWard?: (wardNumber: string) => void;
  heightClassName?: string;
}

export const WardMapPanel: React.FC<WardMapPanelProps> = (props) => {
  return <MapLibreWardMap {...props} />;
};
