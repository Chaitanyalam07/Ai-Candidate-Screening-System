"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { apiFetch, getToken, setToken } from "@/lib/api";

type Me = { id: number; email: string; full_name: string; role: string };

const links = [
  { href: "/dashboard", label: "Overview" },
  { href: "/dashboard/jobs", label: "Jobs" },
  { href: "/dashboard/resumes", label: "Resumes" },
  { href: "/dashboard/tests", label: "Tests" },
  { href: "/dashboard/interviews", label: "Interviews" },
];

export function DashboardShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    apiFetch<Me>("/auth/me")
      .then(setMe)
      .catch(() => {
        setToken(null);
        router.replace("/login");
      });
  }, [router]);

  function logout() {
    setToken(null);
    router.push("/");
  }

  return (
    <div className="flex min-h-full flex-1 bg-zinc-50 dark:bg-black">
      <aside className="hidden w-56 shrink-0 border-r border-zinc-200 bg-white px-4 py-6 dark:border-zinc-800 dark:bg-zinc-950 md:block">
        <Link href="/" className="block text-sm font-semibold text-zinc-900 dark:text-zinc-50">
          HireFlow
        </Link>
        <p className="mt-1 truncate text-xs text-zinc-500">{me?.email ?? "…"}</p>
        <nav className="mt-8 flex flex-col gap-1 text-sm">
          {links.map((l) => {
            const active = pathname === l.href;
            return (
              <Link
                key={l.href}
                href={l.href}
                className={`rounded-lg px-3 py-2 font-medium ${
                  active
                    ? "bg-emerald-50 text-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-100"
                    : "text-zinc-700 hover:bg-zinc-100 dark:text-zinc-300 dark:hover:bg-zinc-900"
                }`}
              >
                {l.label}
              </Link>
            );
          })}
        </nav>
        <button
          type="button"
          onClick={logout}
          className="mt-8 w-full rounded-lg border border-zinc-200 px-3 py-2 text-left text-sm text-zinc-700 hover:bg-zinc-50 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-900"
        >
          Log out
        </button>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-zinc-200 bg-white/90 px-4 py-3 backdrop-blur dark:border-zinc-800 dark:bg-zinc-950/90 md:hidden">
          <span className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">Dashboard</span>
          <button type="button" onClick={logout} className="text-sm text-zinc-600 dark:text-zinc-400">
            Log out
          </button>
        </header>
        <main className="flex-1 p-4 md:p-8">{children}</main>
      </div>
    </div>
  );
}
