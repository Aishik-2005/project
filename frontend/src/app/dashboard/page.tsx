"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Inbox,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { apiFetch } from "@/lib/api";

const WardMapPanel = dynamic(
  () => import("@/components/analytics/WardMapPanel").then((m) => m.WardMapPanel),
  {
    ssr: false,
    loading: () => <div className="h-[260px] rounded-xl bg-slate-100 animate-pulse" />,
  }
);
import {
  DepartmentAnalyticsItem,
  EscalationAlert,
  ExecutiveMetrics,
  Grievance,
  WardAnalyticsItem,
} from "@/types/civicpredict";

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<ExecutiveMetrics | null>(null);
  const [departments, setDepartments] = useState<DepartmentAnalyticsItem[]>([]);
  const [wards, setWards] = useState<WardAnalyticsItem[]>([]);
  const [escalations, setEscalations] = useState<EscalationAlert[]>([]);
  const [topGrievances, setTopGrievances] = useState<Grievance[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiFetch<ExecutiveMetrics>("/analytics/overview"),
      apiFetch<DepartmentAnalyticsItem[]>("/analytics/departments"),
      apiFetch<WardAnalyticsItem[]>("/analytics/wards"),
      apiFetch<EscalationAlert[]>("/escalations"),
      apiFetch<{ items: Grievance[] }>("/grievances?size=5&sort_by=breach_probability&sort_desc=true"),
    ])
      .then(([m, d, w, e, g]) => {
        setMetrics(m);
        setDepartments(d);
        setWards(w);
        setEscalations(e);
        setTopGrievances(g.items);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-headline text-headline-lg text-light-on-surface">
              Executive Municipal Dashboard
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Real-time SLA breach intelligence and proactive escalation status across Bhubaneswar
            </p>
          </div>
          {metrics && (
            <Badge variant="info" className="font-mono">
              SLA Compliance: {metrics.sla_compliance_pct}%
            </Badge>
          )}
        </div>

        {loading || !metrics ? (
          <div className="grid grid-cols-2 md:grid-cols-6 gap-4">
            {[...Array(6)].map((_, i) => (
              <Card key={i} className="p-4 h-24 animate-pulse bg-light-surface-container" />
            ))}
          </div>
        ) : (
          <section className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
            <Card className="p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between text-label-md text-light-on-surface-variant">
                <span>Total</span>
                <Inbox className="w-4 h-4 text-light-secondary" />
              </div>
              <p className="font-headline text-headline-lg tabular-nums">{metrics.total_grievances}</p>
            </Card>
            <Card className="p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between text-label-md text-light-on-surface-variant">
                <span>Pending</span>
                <Clock className="w-4 h-4 text-info" />
              </div>
              <p className="font-headline text-headline-lg tabular-nums">{metrics.pending_grievances}</p>
            </Card>
            <Card className="p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between text-label-md text-light-on-surface-variant">
                <span>Resolved</span>
                <CheckCircle2 className="w-4 h-4 text-success" />
              </div>
              <p className="font-headline text-headline-lg tabular-nums">{metrics.resolved_grievances}</p>
            </Card>
            <Card className="p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between text-label-md text-light-on-surface-variant">
                <span>SLA Breaches</span>
                <AlertTriangle className="w-4 h-4 text-critical" />
              </div>
              <p className="font-headline text-headline-lg text-critical tabular-nums">{metrics.sla_breaches}</p>
            </Card>
            <Card className="p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between text-label-md text-light-on-surface-variant">
                <span>High-Risk AI</span>
                <ShieldAlert className="w-4 h-4 text-warning" />
              </div>
              <p className="font-headline text-headline-lg text-warning tabular-nums">{metrics.high_risk_count}</p>
            </Card>
            <Card className="p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between text-label-md text-light-on-surface-variant">
                <span>Avg Resolution</span>
                <TrendingUp className="w-4 h-4 text-light-primary" />
              </div>
              <p className="font-headline text-headline-lg tabular-nums">{metrics.avg_resolution_hours}h</p>
            </Card>
          </section>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <Card className="lg:col-span-7">
            <CardHeader>
              <CardTitle>Department Workload &amp; High-Risk Distribution</CardTitle>
            </CardHeader>
            <CardContent className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={departments}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="code" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="active_count" name="Active Backlog" fill="#2563EB" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="high_risk_count" name="High-Risk" fill="#B91C1C" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card className="lg:col-span-5">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Active Escalations</CardTitle>
              <Link href="/escalations" className="text-label-md text-light-secondary hover:underline">
                View Queue
              </Link>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              {escalations.length === 0 ? (
                <p className="text-body-sm text-light-on-surface-variant">No active escalations.</p>
              ) : (
                escalations.slice(0, 4).map((e) => (
                  <Link
                    key={e.id}
                    href={`/grievances/${e.grievance_id}`}
                    className="p-3 rounded border border-light-outline-variant bg-light-surface-container-low hover:border-light-secondary flex items-center justify-between gap-3"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <Badge variant={e.level === 2 ? "critical" : "warning"}>{e.level_tag}</Badge>
                        <span className="font-mono text-mono-sm text-light-secondary">{e.complaint_number}</span>
                      </div>
                      <p className="text-body-sm font-medium truncate mt-1">{e.title}</p>
                      <p className="text-xs text-light-on-surface-variant truncate">{e.officer_name}</p>
                    </div>
                    <span className="font-mono text-mono-sm text-critical shrink-0">
                      {e.breach_probability}%
                    </span>
                  </Link>
                ))
              )}
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <Card className="lg:col-span-7">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Highest Risk Grievances</CardTitle>
              <Link href="/grievances" className="text-label-md text-light-secondary hover:underline">
                All Grievances
              </Link>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-light-outline-variant text-label-md text-light-on-surface-variant">
                    <th className="py-2 pr-4">ID</th>
                    <th className="py-2 pr-4">Category</th>
                    <th className="py-2 pr-4">Ward</th>
                    <th className="py-2 pr-4">SLA Left</th>
                    <th className="py-2">Risk %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-light-outline-variant text-body-sm">
                  {topGrievances.map((g) => (
                    <tr key={g.id} className="hover:bg-light-surface-container-low">
                      <td className="py-2.5 pr-4 font-mono text-light-secondary">
                        <Link href={`/grievances/${g.id}`} className="hover:underline">
                          {g.complaint_number}
                        </Link>
                      </td>
                      <td className="py-2.5 pr-4">{g.category}</td>
                      <td className="py-2.5 pr-4">{g.ward_number}</td>
                      <td className="py-2.5 pr-4 font-mono">{g.sla_left_label}</td>
                      <td className="py-2.5">
                        <Badge variant={g.breach_probability >= 75 ? "critical" : "warning"}>
                          {g.breach_probability.toFixed(1)}%
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>

          <Card className="lg:col-span-5">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Bhubaneswar Ward GIS</CardTitle>
              <Link href="/wards" className="text-label-md text-light-secondary hover:underline">
                Full Map
              </Link>
            </CardHeader>
            <CardContent>
              <WardMapPanel wards={wards} heightClassName="h-[260px]" />
            </CardContent>
          </Card>
        </div>

        {metrics && (metrics.category_distribution?.length || metrics.escalation_status_distribution?.length) ? (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <Card className="lg:col-span-7">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Complaint Category Distribution</CardTitle>
                <Badge variant="outline" className="text-[11px]">Actual DB Data</Badge>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2.5">
                {(metrics.category_distribution || []).map((c) => (
                  <div
                    key={c.category}
                    className="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50/80 flex items-center gap-2 text-body-sm"
                  >
                    <span className="font-medium text-slate-800">{c.category}</span>
                    <span className="font-mono font-bold text-indigo-700">{c.count}</span>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card className="lg:col-span-5">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Escalation Status Breakdown</CardTitle>
                <Badge variant="outline" className="text-[11px]">Live Queue</Badge>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-3">
                {(metrics.escalation_status_distribution || []).map((s) => (
                  <div
                    key={s.status}
                    className="flex-1 min-w-[110px] p-3 rounded-xl border border-slate-200 bg-slate-50/80"
                  >
                    <span className="text-xs text-slate-500 block">{s.status}</span>
                    <span className="font-headline text-xl font-bold text-slate-900 tabular-nums">
                      {s.count}
                    </span>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        ) : null}
      </div>
    </AppShell>
  );
}
