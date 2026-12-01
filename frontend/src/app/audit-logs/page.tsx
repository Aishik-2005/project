"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { AuditLog } from "@/types/civicpredict";

export default function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<AuditLog[]>("/audit-logs")
      .then(setLogs)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load audit logs"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <h2 className="font-headline text-headline-lg text-light-on-surface">
            Immutable Audit Logs
          </h2>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Complete forensic trail of officer interventions, SLA policy edits, and automated escalations
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-critical-container text-on-critical-container text-body-sm">
            {error}
          </div>
        )}

        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse" aria-label="Immutable audit logs">
              <thead className="bg-light-surface-container-low border-b border-light-outline-variant text-label-md text-light-on-surface-variant">
                <tr>
                  <th scope="col" className="px-4 py-3">Timestamp</th>
                  <th scope="col" className="px-4 py-3">Actor</th>
                  <th scope="col" className="px-4 py-3">Action</th>
                  <th scope="col" className="px-4 py-3">Target</th>
                  <th scope="col" className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-light-outline-variant text-body-sm">
                {loading ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-6 text-center text-light-on-surface-variant">
                      Loading audit trail...
                    </td>
                  </tr>
                ) : logs.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-6 text-center text-light-on-surface-variant">
                      No audit log entries recorded yet.
                    </td>
                  </tr>
                ) : (
                  logs.map((l) => (
                    <tr key={l.id} className="hover:bg-light-surface-container-low">
                      <td className="px-4 py-3 font-mono text-xs whitespace-nowrap">
                        {new Date(l.timestamp).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 font-medium whitespace-nowrap">{l.actor}</td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <Badge variant="outline" className="font-mono text-[10px]">
                          {l.action}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 font-mono text-light-secondary whitespace-nowrap">
                        {l.target_id}
                      </td>
                      <td className="px-4 py-3">{l.detail}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
