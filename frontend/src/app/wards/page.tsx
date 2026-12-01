"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";

const WardMapPanel = dynamic(
  () => import("@/components/analytics/WardMapPanel").then((m) => m.WardMapPanel),
  {
    ssr: false,
    loading: () => <div className="h-[440px] rounded-xl bg-slate-100 animate-pulse" />,
  }
);
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { WardAnalyticsItem } from "@/types/civicpredict";

export default function WardsPage() {
  const [wards, setWards] = useState<WardAnalyticsItem[]>([]);
  const [selectedWard, setSelectedWard] = useState<string>("");

  useEffect(() => {
    apiFetch<WardAnalyticsItem[]>("/analytics/wards")
      .then((data) => {
        setWards(data);
        if (data.length > 0) setSelectedWard(data[0].ward_number);
      })
      .catch(console.error);
  }, []);

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <h2 className="font-headline text-headline-lg text-light-on-surface">
            Ward Geospatial Intelligence (Google Live Map &amp; MapLibre GIS)
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Spatial hotspot analysis, ward-level SLA compliance, and active complaint clusters
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Bhubaneswar Municipal Wards Live Map</CardTitle>
          </CardHeader>
          <CardContent>
            <WardMapPanel
              wards={wards}
              selectedWard={selectedWard}
              onSelectWard={setSelectedWard}
              heightClassName="h-[440px]"
            />
          </CardContent>
        </Card>

        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-light-surface-container-low border-b border-light-outline-variant text-label-md text-light-on-surface-variant">
                <tr>
                  <th className="px-4 py-3">Ward</th>
                  <th className="px-4 py-3">Zone</th>
                  <th className="px-4 py-3">Active</th>
                  <th className="px-4 py-3">High-Risk</th>
                  <th className="px-4 py-3">Avg Resolution</th>
                  <th className="px-4 py-3">SLA Compliance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-light-outline-variant text-body-sm">
                {wards.map((w) => (
                  <tr
                    key={w.id}
                    onClick={() => setSelectedWard(w.ward_number)}
                    className={`cursor-pointer hover:bg-light-surface-container-low ${
                      selectedWard === w.ward_number ? "bg-info-container/30" : ""
                    }`}
                  >
                    <td className="px-4 py-3 font-semibold">
                      {w.ward_number} · {w.name}
                    </td>
                    <td className="px-4 py-3">{w.zone}</td>
                    <td className="px-4 py-3 font-mono">{w.active_count}</td>
                    <td className="px-4 py-3">
                      <Badge variant={w.high_risk_count >= 2 ? "critical" : "warning"}>
                        {w.high_risk_count} HR
                      </Badge>
                    </td>
                    <td className="px-4 py-3 font-mono">{w.avg_resolution_hours}h</td>
                    <td className="px-4 py-3 font-mono text-success font-semibold">{w.sla_compliance_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
