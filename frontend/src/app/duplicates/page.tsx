"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Link2, Unlink } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { DuplicateCandidate } from "@/types/civicpredict";

export default function DuplicatesPage() {
  const [candidates, setCandidates] = useState<DuplicateCandidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadCandidates = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<DuplicateCandidate[]>("/duplicates");
      setCandidates(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load duplicate candidates");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCandidates();
  }, [loadCandidates]);

  const handleDecision = async (id: number, decision: "linked" | "distinct") => {
    setBusyId(id);
    setError(null);
    try {
      await apiFetch(`/duplicates/${id}/decision`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      await loadCandidates();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit decision");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <h2 className="font-headline text-headline-lg text-light-on-surface">
            Duplicate Incident Detection
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            TF-IDF Cosine Similarity (&ge;80%) + Geospatial Haversine (&le;150m) candidate linking with officer verification
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {error}
          </div>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Pending Verification Queue ({candidates.length})</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {loading ? (
              <p className="text-body-sm text-light-on-surface-variant">Evaluating duplicate pairs...</p>
            ) : candidates.length === 0 ? (
              <p className="text-body-sm text-light-on-surface-variant">No pending duplicate candidates.</p>
            ) : (
              candidates.map((c) => (
                <div
                  key={c.id}
                  className="p-4 rounded-xl border border-light-outline-variant bg-light-surface-container-low flex flex-wrap items-center justify-between gap-4"
                >
                  <div className="flex flex-col gap-1">
                    <div className="flex items-center gap-2">
                      <Badge variant="warning">{c.similarity_pct}% Text Match</Badge>
                      <Badge variant="info">{c.distance_meters}m Apart</Badge>
                      <span className="font-mono text-xs text-light-outline">{c.link_code}</span>
                    </div>
                    <p className="text-body-sm font-medium mt-1">{c.summary}</p>
                    <p className="text-xs text-light-on-surface-variant">
                      Master:{" "}
                      <Link href={`/grievances/${c.master_grievance_id}`} className="font-mono text-light-secondary hover:underline">
                        {c.master_complaint_number}
                      </Link>{" "}
                      &larr; Candidate:{" "}
                      <Link href={`/grievances/${c.duplicate_grievance_id}`} className="font-mono text-light-secondary hover:underline">
                        {c.duplicate_complaint_number}
                      </Link>{" "}
                      · {c.ward_name}
                    </p>
                  </div>

                  <div className="flex gap-2">
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={busyId === c.id}
                      onClick={() => handleDecision(c.id, "linked")}
                    >
                      <Link2 className="w-3.5 h-3.5" /> Confirm &amp; Link
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={busyId === c.id}
                      onClick={() => handleDecision(c.id, "distinct")}
                    >
                      <Unlink className="w-3.5 h-3.5" /> Mark Distinct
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
