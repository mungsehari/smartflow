"use client";

import { useCallback, useEffect, useState } from "react";
import DashboardShell from "@/components/DashboardShell";
import { api } from "@/lib/api";
import type { Integration, IntegrationProvider } from "@/types";

function IntegrationsContent({ orgId }: { orgId: string }) {
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setIntegrations(await api.listIntegrations(orgId));
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load integrations"
      );
    } finally {
      setLoading(false);
    }
  }, [orgId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleConnect(provider: IntegrationProvider) {
    setBusy(provider);
    setError(null);
    try {
      await api.connectIntegration(orgId, { provider, mode: "mock" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Connection failed");
    } finally {
      setBusy(null);
    }
  }

  async function handleDisconnect(id: string) {
    setBusy(id);
    setError(null);
    try {
      await api.disconnectIntegration(orgId, id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Disconnect failed");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Application Integrations</h1>
        <p className="text-sm text-slate-400">
          Zero-budget mock connectors for Zoho CRM and Jira (no paid API keys
          required).
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-white">Zoho CRM (Mock)</h2>
            <p className="text-xs text-slate-400 mt-1">
              Receive lead created webhooks &amp; update CRM records.
            </p>
          </div>
          <button
            onClick={() => handleConnect("zoho_crm")}
            disabled={busy === "zoho_crm"}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {busy === "zoho_crm" ? "Connecting..." : "Connect Zoho"}
          </button>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-white">Atlassian Jira (Mock)</h2>
            <p className="text-xs text-slate-400 mt-1">
              Create Jira issues automatically from workflow actions.
            </p>
          </div>
          <button
            onClick={() => handleConnect("jira")}
            disabled={busy === "jira"}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {busy === "jira" ? "Connecting..." : "Connect Jira"}
          </button>
        </div>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
        <h2 className="text-lg font-semibold">
          Connected Applications ({integrations.length})
        </h2>
        {loading ? (
          <p className="text-sm text-slate-400">Loading...</p>
        ) : integrations.length === 0 ? (
          <p className="text-sm text-slate-400">
            No integrations connected yet. Connect Zoho CRM or Jira above.
          </p>
        ) : (
          <div className="space-y-3">
            {integrations.map((item) => (
              <div
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-white">{item.name}</span>
                    <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-xs text-emerald-300">
                      {item.status}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1 font-mono">
                    ID: {item.id}
                  </p>
                  {item.provider === "zoho_crm" && (
                    <p className="text-xs text-slate-400 mt-0.5 font-mono">
                      Webhook: POST /api/v1/webhooks/zoho/{item.id}
                    </p>
                  )}
                </div>
                <button
                  onClick={() => handleDisconnect(item.id)}
                  disabled={busy === item.id}
                  className="rounded-lg border border-rose-500/40 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/10"
                >
                  Disconnect
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default function IntegrationsPage() {
  return (
    <DashboardShell>
      {({ activeOrg }) =>
        activeOrg ? <IntegrationsContent orgId={activeOrg.id} /> : null
      }
    </DashboardShell>
  );
}
