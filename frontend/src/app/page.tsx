import Link from "next/link";

export default function HomePage() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-center p-6">
      <div className="max-w-xl w-full text-center space-y-6">
        <span className="inline-block rounded-full bg-indigo-500/10 border border-indigo-500/30 px-3 py-1 text-xs font-medium text-indigo-300">
          SmartFlow MVP — Milestone 1
        </span>
        <h1 className="text-4xl font-bold tracking-tight">
          Automate your business workflows with confidence
        </h1>
        <p className="text-slate-400 text-base">
          Connect business applications, execute reliable background workflows,
          and monitor every run from one multi-tenant dashboard.
        </p>
        <div className="flex items-center justify-center gap-4 pt-2">
          <Link
            href="/register"
            className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500 transition"
          >
            Create Account
          </Link>
          <Link
            href="/login"
            className="rounded-lg border border-slate-700 bg-slate-900 px-5 py-2.5 text-sm font-semibold text-slate-200 hover:bg-slate-800 transition"
          >
            Sign In
          </Link>
        </div>
      </div>
    </main>
  );
}
