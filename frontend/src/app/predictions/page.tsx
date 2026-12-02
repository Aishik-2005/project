"use client";

import React, { useState } from "react";
import { BrainCircuit } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge, getRiskVariant } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { PredictionResponse } from "@/types/civicpredict";

export default function PredictionsPage() {
  const [title, setTitle] = useState("Main Water Supply Pipeline Burst near Primary School");
  const [description, setDescription] = useState(
    "Potable water flooding road since morning causing zero pressure across 40 households and school gate hazard."
  );
  const [category, setCategory] = useState("Water Pipeline");
  const [slaWindowHours, setSlaWindowHours] = useState(24);
  const [elapsedHours, setElapsedHours] = useState(18);
  const [nearbyDuplicates, setNearbyDuplicates] = useState(2);
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<PredictionResponse>("/predictions/predict", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          category,
          department_id: 1,
          ward_id: 5,
          sla_window_hours: slaWindowHours,
          elapsed_hours: elapsedHours,
          nearby_duplicates_count: nearbyDuplicates,
        }),
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run SLA prediction");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <h2 className="font-headline text-headline-lg text-light-on-surface">
            SLA Breach Risk Predictor
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Real-time Random Forest SLA breach probability inference &amp; Dynamic Priority Scoring (DPS)
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <Card className="lg:col-span-6">
            <CardHeader>
              <CardTitle>Complaint Parameters</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handlePredict} className="flex flex-col gap-4">
                <div>
                  <label htmlFor="pred-title" className="text-label-md block mb-1">Complaint Title</label>
                  <input
                    id="pred-title"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                  />
                </div>
                <div>
                  <label htmlFor="pred-desc" className="text-label-md block mb-1">Description</label>
                  <textarea
                    id="pred-desc"
                    required
                    rows={3}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    className="w-full px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="pred-cat" className="text-label-md block mb-1">Category</label>
                    <select
                      id="pred-cat"
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="w-full px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                    >
                      <option value="Water Pipeline">Water Pipeline</option>
                      <option value="Water Quality">Water Quality</option>
                      <option value="Drainage">Drainage</option>
                      <option value="Road Repair">Road Repair</option>
                      <option value="Solid Waste">Solid Waste</option>
                      <option value="Street Lighting">Street Lighting</option>
                      <option value="Encroachment">Encroachment</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="pred-sla" className="text-label-md block mb-1">SLA Window (Hours)</label>
                    <input
                      id="pred-sla"
                      type="number"
                      min={1}
                      value={slaWindowHours}
                      onChange={(e) => setSlaWindowHours(Number(e.target.value))}
                      className="w-full px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="pred-elapsed" className="text-label-md block mb-1">Elapsed Hours</label>
                    <input
                      id="pred-elapsed"
                      type="number"
                      min={0}
                      step={0.5}
                      value={elapsedHours}
                      onChange={(e) => setElapsedHours(Number(e.target.value))}
                      className="w-full px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                    />
                  </div>
                  <div>
                    <label className="text-label-md block mb-1">Nearby Duplicates</label>
                    <input
                      type="number"
                      min={0}
                      value={nearbyDuplicates}
                      onChange={(e) => setNearbyDuplicates(Number(e.target.value))}
                      className="w-full px-3 py-2 rounded border border-light-outline-variant text-body-sm"
                    />
                  </div>
                </div>
                <Button type="submit" disabled={loading}>
                  <BrainCircuit className="w-4 h-4" />
                  {loading ? "Running Inference..." : "Run SLA Breach Prediction"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card className="lg:col-span-6">
            <CardHeader>
              <CardTitle>ML Inference Output</CardTitle>
            </CardHeader>
            <CardContent>
              {!result ? (
                <p className="text-body-sm text-light-on-surface-variant">
                  Submit complaint parameters to compute breach probability, Dynamic Priority Score, and contributing factors.
                </p>
              ) : (
                <div className="flex flex-col gap-4">
                  <div className="grid grid-cols-3 gap-3">
                    <div className="p-3 rounded bg-light-surface-container-low border border-light-outline-variant">
                      <span className="text-xs text-light-on-surface-variant block">Breach Probability</span>
                      <span className="font-headline text-headline-lg text-critical tabular-nums">
                        {result.breach_probability}%
                      </span>
                    </div>
                    <div className="p-3 rounded bg-light-surface-container-low border border-light-outline-variant">
                      <span className="text-xs text-light-on-surface-variant block">Dynamic Priority</span>
                      <span className="font-headline text-headline-lg text-light-primary tabular-nums">
                        {result.dynamic_priority_score}
                      </span>
                    </div>
                    <div className="p-3 rounded bg-light-surface-container-low border border-light-outline-variant">
                      <span className="text-xs text-light-on-surface-variant block">Risk Tier &amp; Severity</span>
                      <div className="flex items-center gap-1.5 mt-1 flex-wrap">
                        <Badge variant={getRiskVariant(result.risk_tier)}>
                          {result.risk_tier}
                        </Badge>
                        {result.severity_label && (
                          <Badge variant="outline">
                            {result.severity_label} ({Math.round((result.severity_score ?? 0) * 100)}%)
                          </Badge>
                        )}
                      </div>
                    </div>
                  </div>

                  <div>
                    <h4 className="text-label-md mb-2">Top Contributing Features</h4>
                    <div className="flex flex-col gap-2">
                      {result.contributing_factors.map((f) => (
                        <div key={f.label} className="text-xs">
                          <div className="flex justify-between mb-1">
                            <span>{f.label}</span>
                            <span className="font-mono font-semibold">{f.impact}</span>
                          </div>
                          <div className="h-2 rounded-full bg-light-surface-container overflow-hidden">
                            <div
                              className={`h-full rounded-full ${
                                f.tone === "critical"
                                  ? "bg-critical"
                                  : f.tone === "warning"
                                    ? "bg-warning"
                                    : "bg-light-secondary"
                              }`}
                              style={{ width: `${f.barPercent}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="p-3 rounded bg-info-container text-on-info-container text-body-sm">
                    <strong>Recommended Action:</strong> {result.recommended_action}
                  </div>

                  <div className="text-xs font-mono text-light-outline flex justify-between">
                    <span>Model: {result.model_version}</span>
                    <span>Confidence: {result.confidence_pct}%</span>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
