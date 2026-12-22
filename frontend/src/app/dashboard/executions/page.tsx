"use client";

import { useCallback, useEffect, useState } from "react";
import DashboardShell from "@/components/DashboardShell";
import { api } from "@/lib/api";
import type {
  ExecutionStatus,
  WorkflowExecution,
  WorkflowExecutionDetail,
} from "@/types";

function ExecutionsContent({ orgId }: { orgId: string }) {
  const [executions, setExecutions] = useState<WorkflowExecution[]>([]);
  const [selected, setSelected] = useState<WorkflowExecutionDetail | null>(
    null
  );
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.listExecutions(
        orgId,
        statusFilter ? (statusFilter as ExecutionStatus) : undefined
      );
      setExecutions(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load executions");
    }
  }, [orgId, statusFilter]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleInspect(id: string) {
    setError(null);
    try {
      setSelected(await api.getExecution(orgId, id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load details");
    }
  }

  async function handleRetry(id: string) {
    setError(null);
    try {
      await api.retryExecution(orgId, id);
      await load();
      if (selected?.id === id) {
        setSelected(await api.getExecution(orgId, id));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retry failed");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Execution History</h1>
          <p className="text-sm text-slate-400">
            Inspect step outputs, errors, and manually retry failed runs.
          </p>
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
        >
          <option value="">All Statuses</option>
          <option value="SUCCESS">SUCCESS</option>
          <option value="FAILED">FAILED</option>
          <option value="RETRYING">RETRYING</option>
          <option value="PENDING">PENDING</option>
        </select>
      </div>

      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-3">
          <h2 className="text-lg font-semibold">
            Runs ({executions.length})
          </h2>
          {executions.length === 0 ? (
            <p className="text-sm text-slate-400">No executions found.</p>
          ) : (
            <div className="space-y-2">
              {executions.map((ex) => (
                <div
                  key={ex.id}
                  className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 flex items-center justify-between gap-3"
                >
                  <div>
                    <div className="flex items-center gap-2">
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
                      <span className="font-mono text-xs text-slate-400">
                        {ex.id.slice(0, 8)}...
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mt-1">
                      Attempts: {ex.attempt_count}/{ex.max_attempts} •{" "}
                      {new Date(ex.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {(ex.status === "FAILED" || ex.status === "RETRYING") && (
                      <button
                        onClick={() => handleRetry(ex.id)}
                        className="rounded-lg bg-amber-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-amber-500"
                      >
                        Retry
                      </button>
                    )}
                    <button
                      onClick={() => handleInspect(ex.id)}
                      className="rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-800"
                    >
                      Inspect
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
          <h2 className="text-lg font-semibold">Step Details</h2>
          {!selected ? (
            <p className="text-sm text-slate-400">
              Select an execution to inspect its steps and outputs.
            </p>
          ) : (
            <div className="space-y-4">
              {selected.error_message && (
                <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
                  {selected.error_message}
                </div>
              )}
              {selected.steps.map((step) => (
                <div
                  key={step.id}
                  className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-sm text-white">
                      {step.step_index + 1}. {step.step_name}
                    </span>
                    <span className="text-xs text-slate-400">
                      {step.status}
                    </span>
                  </div>
                  {step.output_data && (
                    <pre className="rounded bg-slate-900 p-2 text-xs text-emerald-300 overflow-x-auto">
                      {JSON.stringify(step.output_data, null, 2)}
                    </pre>
                  )}
                  {step.error_message && (
                    <p className="text-xs text-rose-300">{step.error_message}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export default function ExecutionsPage() {
  return (
    <DashboardShell>
      {({ activeOrg }) =>
        activeOrg ? <ExecutionsContent orgId={activeOrg.id} /> : null
      }
    </DashboardShell>
  );
}
