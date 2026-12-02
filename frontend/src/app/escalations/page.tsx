"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Check, CheckCircle2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { EscalationAlert, EscalationHistoryItem } from "@/types/civicpredict";

export default function EscalationsPage() {
  const [alerts, setAlerts] = useState<EscalationAlert[]>([]);
  const [history, setHistory] = useState<EscalationHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [a, h] = await Promise.all([
        apiFetch<EscalationAlert[]>("/escalations"),
        apiFetch<EscalationHistoryItem[]>("/escalations/history"),
      ]);
      setAlerts(a);
      setHistory(h);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load escalations");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleAck = async (id: number) => {
    setBusyId(id);
    setError(null);
    try {
      await apiFetch(`/escalations/${id}/acknowledge`, {
        method: "POST",
        body: JSON.stringify({ note: "Acknowledged by command officer." }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to acknowledge alert");
    } finally {
      setBusyId(null);
    }
  };

  const handleResolve = async (id: number) => {
    setBusyId(id);
    setError(null);
    try {
      await apiFetch(`/escalations/${id}/resolve`, {
        method: "POST",
        body: JSON.stringify({ note: "Field resolution verified." }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve escalation");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <h2 className="font-headline text-headline-lg text-light-on-surface">
            Proactive Escalation Center
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Level 1 (Proactive Risk &ge;75%) and Level 2 (Statutory SLA Overdue) command queue
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Active Escalation Alerts ({alerts.length})</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {loading ? (
              <p className="text-body-sm text-light-on-surface-variant">Loading active alerts...</p>
            ) : alerts.length === 0 ? (
              <p className="text-body-sm text-light-on-surface-variant">All escalation alerts cleared.</p>
            ) : (
              alerts.map((a) => (
                <div
                  key={a.id}
                  className="p-4 rounded-xl border border-light-outline-variant bg-light-surface-container-low flex flex-wrap items-center justify-between gap-4"
                >
                  <div className="flex flex-col gap-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <Badge variant={a.level === 2 ? "critical" : "warning"}>{a.level_tag}</Badge>
                      <Link
                        href={`/grievances/${a.grievance_id}`}
                        className="font-mono text-mono-sm text-light-secondary hover:underline"
                      >
                        {a.complaint_number}
                      </Link>
                      <span className="font-mono text-xs text-light-outline">{a.alert_code}</span>
                    </div>
                    <p className="font-semibold text-body-md">{a.title}</p>
                    <p className="text-xs text-light-on-surface-variant">
                      Officer: <strong>{a.officer_name}</strong> · {a.ward_name} · {a.remaining_label} · Breach Risk:{" "}
                      <strong>{a.breach_probability}%</strong>
                    </p>
                    {(a.escalation_reason || a.threshold_crossed) && (
                      <p className="text-xs text-slate-600 mt-0.5">
                        <span className="font-semibold text-rose-700">{a.threshold_crossed}</span>
                        {a.escalation_reason ? ` — ${a.escalation_reason}` : ""}
                      </p>
                    )}
                    {a.recommended_action && (
                      <p className="text-xs text-indigo-700 font-medium">
                        Next Action: {a.recommended_action}
                      </p>
                    )}
                  </div>
                  <div className="flex gap-2 shrink-0">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={busyId === a.id}
                      onClick={() => handleAck(a.id)}
                    >
                      <Check className="w-3.5 h-3.5" /> Acknowledge
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={busyId === a.id}
                      onClick={() => handleResolve(a.id)}
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> Resolve
                    </Button>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Escalation History</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            {loading ? (
              <p className="text-body-sm text-light-on-surface-variant">Loading escalation history...</p>
            ) : history.length === 0 ? (
              <p className="text-body-sm text-light-on-surface-variant">No historical escalations yet.</p>
            ) : (
              history.map((h) => (
                <div
                  key={h.id}
                  className="p-3 rounded-xl border border-light-outline-variant flex items-center justify-between text-body-sm gap-3"
                >
                  <div>
                    <span className="font-mono text-xs text-light-secondary mr-2">{h.complaint_number}</span>
                    <Badge variant={h.status === "Resolved" ? "success" : "info"} className="mr-2">
                      {h.status}
                    </Badge>
                    <span>{h.summary}</span>
                  </div>
                  <span className="font-mono text-xs text-light-outline shrink-0">
                    {new Date(h.timestamp).toLocaleString()}
                  </span>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
