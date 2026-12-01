"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Download, Plus, Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { Grievance } from "@/types/civicpredict";

interface PaginatedGrievances {
  items: Grievance[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export default function GrievancesPage() {
  const [grievances, setGrievances] = useState<Grievance[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);

  const [newTitle, setNewTitle] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newCategory, setNewCategory] = useState("Auto");

  const loadGrievances = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        page: String(page),
        size: "10",
        sort_by: "dynamic_priority_score",
        sort_desc: "true",
      });
      if (search) params.set("search", search);
      if (statusFilter) params.set("official_status", statusFilter);
      if (riskFilter) params.set("risk_tier", riskFilter);

      const res = await apiFetch<PaginatedGrievances>(`/grievances?${params.toString()}`);
      setGrievances(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [page, search, statusFilter, riskFilter]);

  useEffect(() => {
    void loadGrievances();
  }, [loadGrievances]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch<Grievance>("/grievances", {
        method: "POST",
        body: JSON.stringify({
          title: newTitle,
          description: newDesc,
          category: newCategory,
          ward_id: 5,
          location_label: "Ward 24 · Saheed Nagar",
          latitude: 20.2882,
          longitude: 85.8453,
          priority: "High",
          sla_window_hours: 24,
        }),
      });
      setShowCreate(false);
      setNewTitle("");
      setNewDesc("");
      await loadGrievances();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-headline text-headline-lg text-light-on-surface">
              Grievance Management
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Server-side paginated queue sorted by Dynamic Priority Score ({total} total)
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              onClick={() => {
                const headers = ["Complaint ID", "Title", "Category", "Department", "Ward", "Status", "DPS", "Breach Risk %", "SLA Left"];
                const rows = grievances.map((g) => [
                  g.complaint_number,
                  `"${g.title.replace(/"/g, '""')}"`,
                  `"${g.category}"`,
                  `"${g.department_name}"`,
                  `"${g.ward_number}"`,
                  g.official_status,
                  g.dynamic_priority_score,
                  g.breach_probability,
                  `"${g.sla_left_label}"`,
                ]);
                const csv = [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
                const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = "civicpredict-sla-compliance-report.csv";
                a.click();
                URL.revokeObjectURL(url);
              }}
            >
              <Download className="w-4 h-4" /> Export CSV
            </Button>
            <Button onClick={() => setShowCreate(!showCreate)}>
              <Plus className="w-4 h-4" /> Register Grievance
            </Button>
          </div>
        </div>

        {showCreate && (
          <Card>
            <CardHeader>
              <CardTitle>Register New Municipal Grievance (Auto-Scored by ML)</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <input
                  required
                  placeholder="Complaint Title"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  className="px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                />
                <select
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value)}
                  className="px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                >
                  <option value="Auto">Auto-Detect via ML Classifier</option>
                  <option value="Water Pipeline">Water Pipeline</option>
                  <option value="Water Quality">Water Quality</option>
                  <option value="Drainage">Drainage</option>
                  <option value="Road Repair">Road Repair</option>
                  <option value="Solid Waste">Solid Waste</option>
                  <option value="Street Lighting">Street Lighting</option>
                  <option value="Encroachment">Encroachment</option>
                </select>
                <textarea
                  required
                  placeholder="Detailed citizen complaint description..."
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  className="md:col-span-2 px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                  rows={3}
                />
                <div className="md:col-span-2 flex justify-end gap-2">
                  <Button type="button" variant="outline" onClick={() => setShowCreate(false)}>
                    Cancel
                  </Button>
                  <Button type="submit">Submit &amp; Score with ML</Button>
                </div>
              </form>
            </CardContent>
          </Card>
        )}

        <Card>
          <CardContent className="p-4 flex flex-wrap items-center gap-3">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="w-4 h-4 text-light-outline absolute left-3 top-2.5" />
              <input
                placeholder="Search ID, title, category, location..."
                value={search}
                onChange={(e) => {
                  setPage(1);
                  setSearch(e.target.value);
                }}
                className="w-full pl-9 pr-3 py-2 rounded border border-light-outline-variant bg-light-surface-container-low text-body-sm"
              />
            </div>

            <select
              value={statusFilter}
              onChange={(e) => {
                setPage(1);
                setStatusFilter(e.target.value);
              }}
              className="px-3 py-2 rounded border border-light-outline-variant text-body-sm"
            >
              <option value="">All Statuses</option>
              <option value="Assigned">Assigned</option>
              <option value="In Progress">In Progress</option>
              <option value="Pending">Pending</option>
              <option value="Escalated">Escalated</option>
              <option value="Resolved">Resolved</option>
            </select>

            <select
              value={riskFilter}
              onChange={(e) => {
                setPage(1);
                setRiskFilter(e.target.value);
              }}
              className="px-3 py-2 rounded border border-light-outline-variant text-body-sm"
            >
              <option value="">All Risk Tiers</option>
              <option value="High">High Risk</option>
              <option value="Medium">Medium Risk</option>
              <option value="Low">Low Risk</option>
            </select>
          </CardContent>
        </Card>

        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-light-surface-container-low border-b border-light-outline-variant text-label-md text-light-on-surface-variant">
                <tr>
                  <th className="px-4 py-3">Complaint ID</th>
                  <th className="px-4 py-3">Title &amp; Category</th>
                  <th className="px-4 py-3">Department</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">SLA Left</th>
                  <th className="px-4 py-3">DPS</th>
                  <th className="px-4 py-3">Breach Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-light-outline-variant text-body-sm">
                {loading ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-light-on-surface-variant">
                      Loading grievances...
                    </td>
                  </tr>
                ) : grievances.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-light-on-surface-variant">
                      No matching grievances found.
                    </td>
                  </tr>
                ) : (
                  grievances.map((g) => (
                    <tr key={g.id} className="hover:bg-light-surface-container-low">
                      <td className="px-4 py-3 font-mono text-light-secondary whitespace-nowrap">
                        <Link href={`/grievances/${g.id}`} className="hover:underline">
                          {g.complaint_number}
                        </Link>
                      </td>
                      <td className="px-4 py-3">
                        <Link href={`/grievances/${g.id}`} className="font-medium hover:underline block">
                          {g.title}
                        </Link>
                        <span className="text-xs text-light-on-surface-variant">
                          {g.category} · {g.location_label}
                        </span>
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">{g.department_name}</td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <Badge
                          variant={
                            g.official_status === "Resolved"
                              ? "success"
                              : g.official_status === "Escalated"
                                ? "critical"
                                : "info"
                          }
                        >
                          {g.official_status}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 font-mono whitespace-nowrap">{g.sla_left_label}</td>
                      <td className="px-4 py-3 font-mono font-semibold">{g.dynamic_priority_score}</td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <Badge
                          variant={
                            g.breach_probability >= 75
                              ? "critical"
                              : g.breach_probability >= 40
                                ? "warning"
                                : "success"
                          }
                        >
                          {g.breach_probability.toFixed(1)}%
                        </Badge>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="px-4 py-3 border-t border-light-outline-variant flex items-center justify-between text-body-sm">
            <span>
              Page {page} of {pages}
            </span>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                Previous
              </Button>
              <Button variant="outline" size="sm" disabled={page >= pages} onClick={() => setPage(page + 1)}>
                Next
              </Button>
            </div>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
