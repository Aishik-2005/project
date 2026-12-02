"use client";

import React, { useState } from "react";
import { FlaskConical, Play } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";

interface StressResult {
  scenario_id: string;
  scenario_name: string;
  description: string;
  input_conditions: string;
  predicted_category: string;
  predicted_department: string;
  breach_probability: number;
  risk_tier: string;
  dynamic_priority_score: number;
  escalation_decision: string;
  expected_operational_response: string;
  identified_weakness: string;
}

interface StressSuite {
  total_scenarios: number;
  escalated_count: number;
  results: StressResult[];
  disclaimer: string;
}

export default function StressTestPage() {
  const [stressSuite, setStressSuite] = useState<StressSuite | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleRunStressTest = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await apiFetch<StressSuite>("/simulation/stress-test", { method: "POST" });
      setStressSuite(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run 10-scenario stress test");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-headline text-headline-lg text-light-on-surface flex items-center gap-2">
              <FlaskConical className="w-6 h-6 text-indigo-600" />
              Deterministic 10-Scenario Stress Test Lab
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Evaluate CivicPredict&apos;s ML routing, SLA predictor, and escalation thresholds across 10 operational stress scenarios
            </p>
          </div>
          <Button type="button" disabled={busy} onClick={handleRunStressTest}>
            <Play className="w-4 h-4" />
            {busy ? "Evaluating..." : "Run 10-Scenario Stress Test"}
          </Button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {error}
          </div>
        )}

        {stressSuite ? (
          <Card>
            <CardHeader className="flex flex-row items-center justify-between flex-wrap gap-2">
              <div>
                <CardTitle>
                  Scenario Results ({stressSuite.escalated_count}/{stressSuite.total_scenarios} Escalated)
                </CardTitle>
                <p className="text-xs text-slate-500 mt-0.5">{stressSuite.disclaimer}</p>
              </div>
              <Badge variant="outline">Deterministic · Real ML Pipeline</Badge>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs" aria-label="10-scenario stress test results">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                  <tr>
                    <th scope="col" className="px-3 py-2.5">Scenario</th>
                    <th scope="col" className="px-3 py-2.5">Input Conditions</th>
                    <th scope="col" className="px-3 py-2.5">ML Output</th>
                    <th scope="col" className="px-3 py-2.5">Escalation Decision</th>
                    <th scope="col" className="px-3 py-2.5">Expected Response &amp; Weakness</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {stressSuite.results.map((r) => (
                    <tr key={r.scenario_id} className="hover:bg-slate-50/80 align-top">
                      <td className="px-3 py-3">
                        <div className="font-semibold text-slate-900">
                          {r.scenario_id} · {r.scenario_name}
                        </div>
                        <div className="text-slate-500 mt-0.5">{r.description}</div>
                      </td>
                      <td className="px-3 py-3 font-mono text-[11px] whitespace-nowrap">{r.input_conditions}</td>
                      <td className="px-3 py-3 whitespace-nowrap">
                        <div className="font-semibold">
                          {r.predicted_category} ({r.predicted_department})
                        </div>
                        <div className="font-mono text-slate-600">
                          Risk: {r.breach_probability}% ({r.risk_tier}) · DPS {r.dynamic_priority_score}
                        </div>
                      </td>
                      <td className="px-3 py-3">
                        <Badge
                          variant={
                            r.escalation_decision.includes("Level 2")
                              ? "critical"
                              : r.escalation_decision.includes("Level 1")
                                ? "warning"
                                : "success"
                          }
                        >
                          {r.escalation_decision}
                        </Badge>
                      </td>
                      <td className="px-3 py-3">
                        <div className="text-slate-800">{r.expected_operational_response}</div>
                        <div className="text-amber-700 mt-1">Weakness: {r.identified_weakness}</div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        ) : (
          <Card className="p-8 text-center text-body-sm text-light-on-surface-variant">
            Click <strong>Run 10-Scenario Stress Test</strong> to evaluate CivicPredict against 10 deterministic municipal stress scenarios.
          </Card>
        )}
      </div>
    </AppShell>
  );
}
