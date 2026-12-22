"use client";

import { useEffect, useState } from "react";
import DashboardShell from "@/components/DashboardShell";
import { api } from "@/lib/api";
import type { AuditLog } from "@/types";

function AuditLogsContent({ orgId }: { orgId: string }) {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listAuditLogs(orgId)
      .then(setLogs)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load logs")
      );
  }, [orgId]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Audit Logs</h1>
        <p className="text-sm text-slate-400">
          Track workflow updates, integration connections, and manual retries.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
        {logs.length === 0 ? (
          <p className="text-sm text-slate-400">No audit events recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs text-slate-400">
                <tr>
                  <th className="py-2 pr-4">Action</th>
                  <th className="py-2 pr-4">Resource</th>
                  <th className="py-2 pr-4">Details</th>
                  <th className="py-2 pr-4">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {logs.map((log) => (
                  <tr key={log.id}>
                    <td className="py-2.5 pr-4 font-mono text-xs text-indigo-300">
                      {log.action}
                    </td>
                    <td className="py-2.5 pr-4 text-xs text-slate-300">
                      {log.resource_type}
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-xs text-slate-400">
                      {JSON.stringify(log.details)}
                    </td>
                    <td className="py-2.5 pr-4 text-xs text-slate-400">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default function AuditLogsPage() {
  return (
    <DashboardShell>
      {({ activeOrg }) =>
        activeOrg ? <AuditLogsContent orgId={activeOrg.id} /> : null
      }
    </DashboardShell>
  );
}
