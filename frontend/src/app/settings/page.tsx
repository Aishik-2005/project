"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Save } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { SlaPolicy } from "@/types/civicpredict";

export default function SettingsPage() {
  const [policies, setPolicies] = useState<SlaPolicy[]>([]);
  const [draftCutoffs, setDraftCutoffs] = useState<Record<number, number>>({});
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPolicies = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch<SlaPolicy[]>("/sla-policies");
      setPolicies(res);
      const drafts: Record<number, number> = {};
      for (const p of res) {
        drafts[p.id] = p.level1_risk_cutoff;
      }
      setDraftCutoffs(drafts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load SLA policies");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPolicies();
  }, [loadPolicies]);

  const handleUpdateCutoff = async (id: number) => {
    const cutoff = draftCutoffs[id];
    if (cutoff === undefined || Number.isNaN(cutoff) || cutoff < 50 || cutoff > 95) {
      setError("Level 1 Risk Cutoff must be between 50% and 95%.");
      return;
    }
    setMessage(null);
    setError(null);
    setSavingId(id);
    try {
      await apiFetch(`/sla-policies/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ level1_risk_cutoff: cutoff }),
      });
      setMessage("SLA Policy threshold updated successfully.");
      await loadPolicies();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update policy");
    } finally {
      setSavingId(null);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <h2 className="font-headline text-headline-lg text-light-on-surface">
            SLA Policies &amp; Escalation Thresholds
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Configure operational targets separate from statutory deadlines (Admin RBAC enforced)
          </p>
        </div>

        {message && (
          <div className="p-3 rounded-xl bg-success-container text-on-success-container text-body-sm">
            {message}
          </div>
        )}
        {error && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Departmental SLA Configurations</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {loading ? (
              <div className="py-8 text-center text-body-sm text-light-on-surface-variant">
                Loading SLA policies...
              </div>
            ) : policies.length === 0 ? (
              <div className="py-8 text-center text-body-sm text-light-on-surface-variant">
                No SLA policies configured.
              </div>
            ) : (
              policies.map((p) => (
                <div
                  key={p.id}
                  className="p-4 rounded-xl border border-light-outline-variant bg-light-surface-container-low flex flex-wrap items-center justify-between gap-4"
                >
                  <div>
                    <p className="font-semibold text-body-md">
                      {p.department_name} · {p.category}
                    </p>
                    <p className="text-xs text-light-on-surface-variant font-mono">
                      Statutory SLA: {p.statutory_hours}h · Operational Target: {p.operational_target_hours}h
                    </p>
                  </div>

                  <div className="flex items-center gap-3">
                    <label
                      htmlFor={`cutoff-${p.id}`}
                      className="text-xs text-light-on-surface-variant"
                    >
                      Level 1 Risk Cutoff (%):
                    </label>
                    <input
                      id={`cutoff-${p.id}`}
                      type="number"
                      min={50}
                      max={95}
                      value={draftCutoffs[p.id] ?? p.level1_risk_cutoff}
                      onChange={(e) =>
                        setDraftCutoffs((prev) => ({
                          ...prev,
                          [p.id]: Number(e.target.value),
                        }))
                      }
                      className="w-20 px-2 py-1 rounded border border-light-outline-variant bg-white font-mono text-body-sm"
                    />
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={savingId === p.id}
                      onClick={() => handleUpdateCutoff(p.id)}
                    >
                      <Save className="w-3.5 h-3.5" />
                      {savingId === p.id ? "Saving..." : "Save"}
                    </Button>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
