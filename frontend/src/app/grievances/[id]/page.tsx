"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, ShieldAlert, CheckCircle2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge, getRiskVariant } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { Grievance } from "@/types/civicpredict";

export default function GrievanceDetailPage() {
  const params = useParams<{ id: string }>();
  const [grievance, setGrievance] = useState<Grievance | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionBusy, setActionBusy] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadDetail = useCallback(async () => {
    if (!params?.id) return;
    setLoading(true);
    setErrorMessage(null);
    try {
      const data = await apiFetch<Grievance>(`/grievances/${params.id}`);
      setGrievance(data);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to load complaint dossier");
    } finally {
      setLoading(false);
    }
  }, [params?.id]);

  useEffect(() => {
    void loadDetail();
  }, [loadDetail]);

  const handleEscalate = async () => {
    if (!grievance) return;
    setActionBusy(true);
    setStatusMessage(null);
    setErrorMessage(null);
    try {
      await apiFetch(`/escalations/trigger?grievance_id=${grievance.id}`, { method: "POST" });
      setStatusMessage("Proactive escalation triggered.");
      await loadDetail();
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to trigger escalation");
    } finally {
      setActionBusy(false);
    }
  };

  const handleResolve = async () => {
    if (!grievance) return;
    setActionBusy(true);
    setStatusMessage(null);
    setErrorMessage(null);
    try {
      await apiFetch(`/grievances/${grievance.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          official_status: "Resolved",
          note: "Resolved and verified by Municipal Nodal Officer.",
        }),
      });
      setStatusMessage("Grievance marked as Resolved.");
      await loadDetail();
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to resolve grievance");
    } finally {
      setActionBusy(false);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-5">
        <div className="flex items-center justify-between">
          <Link
            href="/grievances"
            className="inline-flex items-center gap-2 text-body-sm text-light-secondary hover:underline"
          >
            <ArrowLeft className="w-4 h-4" /> Back to Grievances
          </Link>
          {grievance && grievance.official_status !== "Resolved" && (
            <div className="flex gap-2">
              {grievance.official_status !== "Escalated" && (
                <Button variant="danger" size="sm" disabled={actionBusy} onClick={handleEscalate}>
                  <ShieldAlert className="w-4 h-4" /> Trigger Escalation
                </Button>
              )}
              <Button variant="primary" size="sm" disabled={actionBusy} onClick={handleResolve}>
                <CheckCircle2 className="w-4 h-4" /> Mark Resolved
              </Button>
            </div>
          )}
        </div>

        {statusMessage && (
          <div className="p-3 rounded-xl bg-success-container text-on-success-container text-body-sm">
            {statusMessage}
          </div>
        )}
        {errorMessage && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {errorMessage}
          </div>
        )}

        {loading ? (
          <Card className="p-8 text-center">Loading complaint dossier...</Card>
        ) : !grievance ? (
          <Card className="p-8 text-center text-light-on-surface-variant">
            Complaint dossier not found or unavailable.
          </Card>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-8 flex flex-col gap-5">
              <Card>
                <CardHeader>
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <span className="font-mono text-mono-sm text-light-secondary">
                      {grievance.complaint_number}
                    </span>
                    <Badge variant={grievance.official_status === "Resolved" ? "success" : "info"}>
                      {grievance.official_status}
                    </Badge>
                    <Badge variant={getRiskVariant(grievance.risk_tier)}>
                      {grievance.risk_tier} Risk ({grievance.breach_probability}%)
                    </Badge>
                  </div>
                  <CardTitle>{grievance.title}</CardTitle>
                </CardHeader>
                <CardContent className="flex flex-col gap-4">
                  <p className="text-body-md text-light-on-surface">{grievance.description}</p>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-3 border-t border-light-outline-variant text-body-sm">
                    <div>
                      <span className="text-light-on-surface-variant block text-xs">Department</span>
                      <span className="font-semibold">{grievance.department_name}</span>
                    </div>
                    <div>
                      <span className="text-light-on-surface-variant block text-xs">Ward</span>
                      <span className="font-semibold">
                        {grievance.ward_number} · {grievance.ward_name}
                      </span>
                    </div>
                    <div>
                      <span className="text-light-on-surface-variant block text-xs">SLA Remaining</span>
                      <span className="font-mono font-semibold">{grievance.sla_left_label}</span>
                    </div>
                    <div>
                      <span className="text-light-on-surface-variant block text-xs">Dynamic Priority</span>
                      <span className="font-mono font-semibold">{grievance.dynamic_priority_score} / 100</span>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Timeline &amp; Audit Events</CardTitle>
                </CardHeader>
                <CardContent className="flex flex-col gap-3">
                  {grievance.timeline.map((t) => (
                    <div key={t.id} className="p-3 rounded bg-light-surface-container-low border border-light-outline-variant">
                      <div className="flex justify-between text-xs text-light-on-surface-variant mb-1">
                        <span className="font-semibold text-light-on-surface">{t.title}</span>
                        <span className="font-mono">{new Date(t.timestamp).toLocaleString()}</span>
                      </div>
                      <p className="text-body-sm">{t.detail}</p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>

            <div className="lg:col-span-4 flex flex-col gap-5">
              <Card>
                <CardHeader>
                  <CardTitle>Recommended Action</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-body-sm text-light-on-surface">{grievance.recommended_action}</p>
                </CardContent>
              </Card>

              {grievance.duplicate_refs.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle>Linked Duplicate Candidates</CardTitle>
                  </CardHeader>
                  <CardContent className="flex flex-col gap-2">
                    {grievance.duplicate_refs.map((d) => (
                      <div key={d.linkId} className="p-2.5 rounded border border-light-outline-variant text-xs">
                        <div className="flex justify-between font-mono font-semibold">
                          <span>{d.complaintId}</span>
                          <span>{d.similarityPct}% match</span>
                        </div>
                        <p className="text-light-on-surface-variant mt-1">{d.summary}</p>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
