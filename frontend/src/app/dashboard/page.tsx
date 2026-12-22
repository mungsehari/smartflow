"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import DashboardShell from "@/components/DashboardShell";
import { api } from "@/lib/api";
import type { DashboardSummary, Integration } from "@/types";

function OverviewContent({ orgId }: { orgId: string }) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [simulating, setSimulating] = useState(false);
  const [simMessage, setSimMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [sum, ints] = await Promise.all([
        api.getDashboardSummary(orgId),
        api.listIntegrations(orgId),
      ]);
      setSummary(sum);
      setIntegrations(ints);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load summary");
    }
  }, [orgId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const zohoIntegration = integrations.find(
    (i) => i.provider === "zoho_crm" && i.status === "CONNECTED"
  );

  async function handleSimulateLead() {
    if (!zohoIntegration) return;
    setSimulating(true);
    setSimMessage(null);
    setError(null);
    try {
      const leadId = `lead_${Date.now()}`;
      const res = await api.simulateZohoWebhook(zohoIntegration.id, {
        event_key: `zoho.lead.created:${leadId}`,
        event_type: "zoho.lead.created",
        lead: {
          id: leadId,
          name: "Rahul Sharma",
          email: "rahul.sharma@example.com",
          source: "Website",
        },
      });
      setSimMessage(
        `Webhook ${res.status}: triggered ${res.triggered_executions.length} workflow execution(s).`
      );
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed");
    } finally {
      setSimulating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Dashboard Overview</h1>
          <p className="text-sm text-slate-400">
            Monitor workflows, integrations, and recent execution runs.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {zohoIntegration ? (
            <button
              onClick={handleSimulateLead}
              disabled={simulating}
              className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50 transition"
            >
              {simulating ? "Simulating..." : "Simulate Zoho Lead Event"}
            </button>
          ) : (
            <Link
              href="/dashboard/integrations"
              className="rounded-lg border border-indigo-500/40 bg-indigo-500/10 px-4 py-2 text-sm font-medium text-indigo-300 hover:bg-indigo-500/20 transition"
            >
              Connect Zoho CRM to Simulate
            </Link>
          )}
        </div>
      </div>

      {simMessage && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          {simMessage}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {summary && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
              <p className="text-xs text-slate-400">Total Workflows</p>
              <p className="text-3xl font-bold mt-1">
                {summary.total_workflows}
              </p>
              <p className="text-xs text-indigo-400 mt-1">
                {summary.active_workflows} active
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
              <p className="text-xs text-slate-400">Successful Runs</p>
              <p className="text-3xl font-bold text-emerald-400 mt-1">
                {summary.successful_executions}
              </p>
              <p className="text-xs text-slate-400 mt-1">
                of {summary.total_executions} total
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
              <p className="text-xs text-slate-400">Failed / Retrying</p>
              <p className="text-3xl font-bold text-rose-400 mt-1">
                {summary.failed_executions + summary.retrying_executions}
              </p>
              <p className="text-xs text-amber-400 mt-1">
                {summary.retrying_executions} retrying
              </p>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
              <p className="text-xs text-slate-400">Connected Apps</p>
              <p className="text-3xl font-bold mt-1">
                {summary.connected_integrations}
              </p>
              <Link
                href="/dashboard/integrations"
                className="text-xs text-indigo-400 hover:underline mt-1 inline-block"
              >
                Manage apps →
              </Link>
            </div>
          </div>

          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Recent Executions</h2>
              <Link
                href="/dashboard/executions"
                className="text-xs text-indigo-400 hover:underline"
              >
                View all →
              </Link>
            </div>

            {summary.recent_executions.length === 0 ? (
              <p className="text-sm text-slate-400">
                No executions yet. Create &amp; activate a workflow, then test
                or simulate a Zoho lead event.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-800 text-xs text-slate-400">
                    <tr>
                      <th className="py-2 pr-4">Execution ID</th>
                      <th className="py-2 pr-4">Status</th>
                      <th className="py-2 pr-4">Attempts</th>
                      <th className="py-2 pr-4">Created</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {summary.recent_executions.map((ex) => (
                      <tr key={ex.id}>
                        <td className="py-2.5 pr-4 font-mono text-xs text-slate-300">
                          {ex.id.slice(0, 8)}...
                        </td>
                        <td className="py-2.5 pr-4">
                          <span
                            className={`rounded px-2 py-0.5 text-xs font-medium ${
                              ex.status === "SUCCESS"
                                ? "bg-emerald-500/20 text-emerald-300"
                                : ex.status === "FAILED"
                                ? "bg-rose-500/20 text-rose-300"
                                : ex.status === "RETRYING"
                                ? "bg-amber-500/20 text-amber-300"
                                : "bg-slate-800 text-slate-300"
                            }`}
                          >
                            {ex.status}
                          </span>
                        </td>
                        <td className="py-2.5 pr-4 text-slate-300">
                          {ex.attempt_count}/{ex.max_attempts}
                        </td>
                        <td className="py-2.5 pr-4 text-xs text-slate-400">
                          {new Date(ex.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

export default function DashboardPage() {
  return (
    <DashboardShell>
      {({ activeOrg }) =>
        activeOrg ? <OverviewContent orgId={activeOrg.id} /> : null
      }
    </DashboardShell>
  );
}
