"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { FormEvent, ReactNode, useEffect, useState } from "react";
import { api, getActiveOrgId, getTokens, setActiveOrgId } from "@/lib/api";
import type { Organization, User } from "@/types";

interface DashboardShellProps {
  children: (ctx: {
    user: User;
    organizations: Organization[];
    activeOrg: Organization | null;
  }) => ReactNode;
}

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview" },
  { href: "/dashboard/integrations", label: "Integrations" },
  { href: "/dashboard/workflows", label: "Workflows" },
  { href: "/dashboard/executions", label: "Executions" },
  { href: "/dashboard/audit-logs", label: "Audit Logs" },
];

export default function DashboardShell({ children }: DashboardShellProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [activeOrg, setActiveOrg] = useState<Organization | null>(null);
  const [loading, setLoading] = useState(true);
  const [showNewOrg, setShowNewOrg] = useState(false);
  const [newOrgName, setNewOrgName] = useState("");
  const [creatingOrg, setCreatingOrg] = useState(false);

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
        const savedId = getActiveOrgId();
        const found = orgs.find((o) => o.id === savedId) || orgs[0] || null;
        if (found) {
          setActiveOrg(found);
          setActiveOrgId(found.id);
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

  async function handleCreateOrg(e: FormEvent) {
    e.preventDefault();
    if (!newOrgName.trim()) return;
    setCreatingOrg(true);
    try {
      const created = await api.createOrganization({ name: newOrgName.trim() });
      setOrganizations((prev) => [created, ...prev]);
      setActiveOrg(created);
      setActiveOrgId(created.id);
      setNewOrgName("");
      setShowNewOrg(false);
    } finally {
      setCreatingOrg(false);
    }
  }

  function handleSelectOrg(orgId: string) {
    const found = organizations.find((o) => o.id === orgId) || null;
    setActiveOrg(found);
    if (found) setActiveOrgId(found.id);
  }

  function handleLogout() {
    api.logout();
    router.push("/login");
  }

  if (loading || !user) {
    return (
      <main className="min-h-screen bg-slate-950 text-slate-300 flex items-center justify-center">
        Loading SmartFlow...
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/80 px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Link href="/dashboard" className="text-lg font-bold text-white">
            SmartFlow
          </Link>
          <nav className="flex items-center gap-1">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                    active
                      ? "bg-indigo-600 text-white"
                      : "text-slate-300 hover:bg-slate-800"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {organizations.length > 0 && (
            <select
              value={activeOrg?.id || ""}
              onChange={(e) => handleSelectOrg(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-white focus:border-indigo-500 focus:outline-none"
            >
              {organizations.map((org) => (
                <option key={org.id} value={org.id}>
                  {org.name} ({org.role})
                </option>
              ))}
            </select>
          )}
          <button
            onClick={() => setShowNewOrg((v) => !v)}
            className="rounded-lg border border-indigo-500/40 bg-indigo-500/10 px-3 py-1.5 text-xs font-medium text-indigo-300 hover:bg-indigo-500/20 transition"
          >
            + New Org
          </button>
          <span className="text-xs text-slate-400 hidden sm:inline">
            {user.email}
          </span>
          <button
            onClick={handleLogout}
            className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-slate-800 transition"
          >
            Sign Out
          </button>
        </div>
      </header>

      {showNewOrg && (
        <div className="border-b border-slate-800 bg-slate-900/50 px-6 py-3">
          <form
            onSubmit={handleCreateOrg}
            className="max-w-xl flex items-center gap-3"
          >
            <input
              type="text"
              required
              minLength={2}
              value={newOrgName}
              onChange={(e) => setNewOrgName(e.target.value)}
              placeholder="New organization name..."
              className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-white focus:border-indigo-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={creatingOrg}
              className="rounded-lg bg-indigo-600 px-4 py-1.5 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {creatingOrg ? "Creating..." : "Create"}
            </button>
          </form>
        </div>
      )}

      <main className="flex-1 max-w-6xl w-full mx-auto p-6">
        {!activeOrg ? (
          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-8 text-center space-y-4">
            <h2 className="text-xl font-semibold">
              Create your first Organization
            </h2>
            <p className="text-sm text-slate-400">
              Organizations isolate your integrations, workflows, and execution
              logs.
            </p>
            <form
              onSubmit={handleCreateOrg}
              className="max-w-md mx-auto flex gap-3"
            >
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
                disabled={creatingOrg}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                {creatingOrg ? "Creating..." : "Create"}
              </button>
            </form>
          </div>
        ) : (
          children({ user, organizations, activeOrg })
        )}
      </main>
    </div>
  );
}
