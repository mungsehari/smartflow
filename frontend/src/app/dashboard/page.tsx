"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, getTokens } from "@/lib/api";
import type { Organization, OrganizationMember, User } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null);
  const [members, setMembers] = useState<OrganizationMember[]>([]);
  const [newOrgName, setNewOrgName] = useState("");
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const { accessToken } = getTokens();
    if (!accessToken) {
      router.replace("/login");
      return;
    }

    async function load() {
      try {
        const [me, orgs] = await Promise.all([
          api.getMe(),
          api.listOrganizations(),
        ]);
        setUser(me);
        setOrganizations(orgs);
        if (orgs.length > 0) {
          setSelectedOrg(orgs[0]);
        }
      } catch {
        api.logout();
        router.replace("/login");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [router]);

  useEffect(() => {
    if (!selectedOrg) {
      setMembers([]);
      return;
    }
    api
      .listMembers(selectedOrg.id)
      .then(setMembers)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load members"),
      );
  }, [selectedOrg]);

  async function handleCreateOrg(e: FormEvent) {
    e.preventDefault();
    if (!newOrgName.trim()) return;
    setError(null);
    setCreating(true);
    try {
      const created = await api.createOrganization({ name: newOrgName.trim() });
      setOrganizations((prev) => [created, ...prev]);
      setSelectedOrg(created);
      setNewOrgName("");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not create organization",
      );
    } finally {
      setCreating(false);
    }
  }

  function handleLogout() {
    api.logout();
    router.push("/login");
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-slate-950 text-slate-300 flex items-center justify-center">
        Loading SmartFlow...
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/60 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="text-lg font-bold text-white">SmartFlow</span>
          <span className="rounded bg-indigo-500/20 px-2 py-0.5 text-xs text-indigo-300">
            Milestone 1
          </span>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-sm text-slate-300">
            {user?.name} ({user?.email})
          </span>
          <button
            onClick={handleLogout}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-slate-800 transition"
          >
            Sign Out
          </button>
        </div>
      </header>

      <div className="max-w-5xl mx-auto p-6 space-y-6">
        {error && (
          <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
          <h2 className="text-lg font-semibold">Create Organization</h2>
          <form onSubmit={handleCreateOrg} className="flex gap-3">
            <input
              type="text"
              required
              minLength={2}
              value={newOrgName}
              onChange={(e) => setNewOrgName(e.target.value)}
              placeholder="e.g. Acme Automations"
              className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={creating}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50 transition"
            >
              {creating ? "Creating..." : "Create"}
            </button>
          </form>
        </section>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
            <h2 className="text-lg font-semibold">
              Your Organizations ({organizations.length})
            </h2>
            {organizations.length === 0 ? (
              <p className="text-sm text-slate-400">
                No organizations yet. Create your first organization above.
              </p>
            ) : (
              <ul className="space-y-2">
                {organizations.map((org) => (
                  <li key={org.id}>
                    <button
                      onClick={() => setSelectedOrg(org)}
                      className={`w-full text-left rounded-xl border p-3 transition ${
                        selectedOrg?.id === org.id
                          ? "border-indigo-500 bg-indigo-500/10"
                          : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-white">
                          {org.name}
                        </span>
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300">
                          {org.role}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">
                        slug: {org.slug}
                      </p>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 space-y-4">
            <h2 className="text-lg font-semibold">
              {selectedOrg
                ? `${selectedOrg.name} — Members`
                : "Organization Members"}
            </h2>
            {!selectedOrg ? (
              <p className="text-sm text-slate-400">
                Select an organization to view members.
              </p>
            ) : (
              <ul className="space-y-2">
                {members.map((m) => (
                  <li
                    key={m.id}
                    className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 p-3"
                  >
                    <div>
                      <p className="text-sm font-medium text-white">{m.name}</p>
                      <p className="text-xs text-slate-400">{m.email}</p>
                    </div>
                    <span className="rounded bg-indigo-500/20 px-2 py-0.5 text-xs text-indigo-300">
                      {m.role}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}
