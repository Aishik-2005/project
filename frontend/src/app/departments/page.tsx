"use client";

import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { DepartmentAnalyticsItem } from "@/types/civicpredict";

export default function DepartmentsPage() {
  const [departments, setDepartments] = useState<DepartmentAnalyticsItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<DepartmentAnalyticsItem[]>("/analytics/departments")
      .then(setDepartments)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load department analytics"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <h2 className="font-headline text-headline-lg text-light-on-surface">
            Department Analytics
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Workload distribution, high-risk concentrations, and SLA compliance by municipal wing
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>SLA Compliance &amp; Active Backlog by Department</CardTitle>
          </CardHeader>
          <CardContent className="h-72" aria-label="Department SLA compliance and backlog bar chart">
            {loading ? (
              <div className="h-full rounded-xl bg-slate-100 animate-pulse" />
            ) : departments.length === 0 ? (
              <div className="h-full flex items-center justify-center text-body-sm text-light-on-surface-variant">
                No department analytics available.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={departments}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="code" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="sla_compliance_pct" name="SLA Compliance %" fill="#15803D" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="active_count" name="Active Grievances" fill="#2563EB" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        {!loading && departments.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {departments.map((d) => (
              <Card key={d.id} className="p-5 flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <span className="font-title text-title-sm">{d.name}</span>
                  <Badge variant="outline">{d.code}</Badge>
                </div>
                <div className="grid grid-cols-2 gap-2 text-body-sm">
                  <div>
                    <span className="text-xs text-light-on-surface-variant block">Active Backlog</span>
                    <span className="font-mono font-bold text-lg">{d.active_count}</span>
                  </div>
                  <div>
                    <span className="text-xs text-light-on-surface-variant block">High Risk</span>
                    <span className="font-mono font-bold text-lg text-critical">{d.high_risk_count}</span>
                  </div>
                  <div>
                    <span className="text-xs text-light-on-surface-variant block">SLA Compliance</span>
                    <span className="font-mono font-semibold text-success">{d.sla_compliance_pct}%</span>
                  </div>
                  <div>
                    <span className="text-xs text-light-on-surface-variant block">Avg Resolution</span>
                    <span className="font-mono font-semibold">{d.avg_resolution_hours}h</span>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
