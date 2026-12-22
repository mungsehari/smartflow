"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import DashboardShell from "@/components/DashboardShell";
import { api } from "@/lib/api";
import type { Workflow } from "@/types";

function WorkflowsContent({ orgId }: { orgId: string }) {
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [name, setName] = useState("");
  const [triggerType, setTriggerType] = useState("zoho.lead.created");
  const [actionType, setActionType] = useState("jira.create_issue");
  const [projectKey, setProjectKey] = useState("CRM");
  const [summaryTemplate, setSummaryTemplate] = useState(
    "New lead: {{lead.name}}"
  );
  const [simulateFailure, setSimulateFailure] = useState(false);
  const [creating, setCreating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setWorkflows(await api.listWorkflows(orgId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load workflows");
    }
  }, [orgId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setCreating(true);
    setError(null);
    setMessage(null);
    try {
      const actions =
        actionType === "ai_then_jira"
          ? [
              {
                type: "ai.predict",
                name: "AI Lead Classifier (.pt)",
                config: { simulate_failure: simulateFailure },
              },
              {
                type: "jira.create_issue",
                name: "Create Jira Issue",
                config: {
                  project_key: projectKey,
                  summary_template: `[{{steps.0.label}}] ${summaryTemplate}`,
                },
              },
            ]
          : [
              {
                type: actionType,
                name: actionType,
                config:
                  actionType === "ai.predict"
                    ? { simulate_failure: simulateFailure }
                    : actionType === "jira.create_issue"
                    ? {
                        project_key: projectKey,
                        summary_template: summaryTemplate,
                        simulate_failure: simulateFailure,
                      }
                    : actionType === "zoho.update_record"
                    ? {
                        module: "Leads",
                        fields: { Lead_Status: "Contacted" },
                        simulate_failure: simulateFailure,
                      }
                    : {
                        method: "POST",
                        url: "https://httpbin.org/post",
                        simulate_failure: simulateFailure,
                      },
              },
            ];

      await api.createWorkflow(orgId, {
        name: name.trim(),
        definition: {
          trigger: { type: triggerType },
          conditions: [],
          actions,
        },
      });
      setName("");
      setMessage("Workflow created! Activate it to run on incoming events.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    } finally {
      setCreating(false);
    }
  }

  async function handleToggle(wf: Workflow) {
    setError(null);
    try {
      if (wf.status === "ACTIVE") {
        await api.deactivateWorkflow(orgId, wf.id);
      } else {
        await api.activateWorkflow(orgId, wf.id);
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Status update failed");
    }
  }

  async function handleTest(wf: Workflow) {
    setError(null);
    setMessage(null);
    try {
      const exec = await api.testWorkflow(orgId, wf.id);
      setMessage(
        `Test run ${exec.id.slice(0, 8)}... finished with status: ${exec.status}`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Test run failed");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Workflows</h1>
        <p className="text-sm text-slate-400">
          Configure Trigger → Actions automations for your organization.
        </p>
      </div>

      {message && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
        <h2 className="text-lg font-semibold">Create New Workflow</h2>
        <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-slate-400 mb-1">
              Workflow Name
            </label>
            <input
              type="text"
              required
              minLength={2}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Zoho Lead to Jira Issue"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Trigger</label>
            <select
              value={triggerType}
              onChange={(e) => setTriggerType(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
            >
              <option value="zoho.lead.created">Zoho Lead Created</option>
              <option value="webhook.received">Incoming Webhook</option>
              <option value="manual">Manual Trigger</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Action</label>
            <select
              value={actionType}
              onChange={(e) => setActionType(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
            >
              <option value="jira.create_issue">Create Jira Issue (Mock)</option>
              <option value="ai.predict">AI Lead Classifier (.pt Model)</option>
              <option value="ai_then_jira">AI Classifier (.pt) → Create Jira Issue</option>
              <option value="zoho.update_record">Update Zoho Record (Mock)</option>
              <option value="http.request">Send HTTP Request</option>
            </select>
          </div>

          {(actionType === "jira.create_issue" || actionType === "ai_then_jira") && (
            <>
              <div>
                <label className="block text-xs text-slate-400 mb-1">
                  Jira Project Key
                </label>
                <input
                  type="text"
                  value={projectKey}
                  onChange={(e) => setProjectKey(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-xs text-slate-400 mb-1">
                  Summary Template
                </label>
                <input
                  type="text"
                  value={summaryTemplate}
                  onChange={(e) => setSummaryTemplate(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                />
              </div>
            </>
          )}

          <div className="md:col-span-2 flex items-center justify-between pt-2">
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={simulateFailure}
                onChange={(e) => setSimulateFailure(e.target.checked)}
                className="rounded border-slate-700"
              />
              Simulate failure (to test retry engine)
            </label>
            <button
              type="submit"
              disabled={creating}
              className="rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {creating ? "Creating..." : "Create Workflow"}
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
        <h2 className="text-lg font-semibold">
          All Workflows ({workflows.length})
        </h2>
        {workflows.length === 0 ? (
          <p className="text-sm text-slate-400">No workflows created yet.</p>
        ) : (
          <div className="space-y-3">
            {workflows.map((wf) => (
              <div
                key={wf.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-white">{wf.name}</span>
                    <span
                      className={`rounded px-2 py-0.5 text-xs font-medium ${
                        wf.status === "ACTIVE"
                          ? "bg-emerald-500/20 text-emerald-300"
                          : "bg-slate-800 text-slate-300"
                      }`}
                    >
                      {wf.status}
                    </span>
                    <span className="text-xs text-slate-500">v{wf.version}</span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1 font-mono">
                    Trigger:{" "}
                    {String(
                      (wf.definition.trigger as { type?: string })?.type || "-"
                    )}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleTest(wf)}
                    className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
                  >
                    Test Run
                  </button>
                  <button
                    onClick={() => handleToggle(wf)}
                    className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
                  >
                    {wf.status === "ACTIVE" ? "Pause" : "Activate"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default function WorkflowsPage() {
  return (
    <DashboardShell>
      {({ activeOrg }) =>
        activeOrg ? <WorkflowsContent orgId={activeOrg.id} /> : null
      }
    </DashboardShell>
  );
}
