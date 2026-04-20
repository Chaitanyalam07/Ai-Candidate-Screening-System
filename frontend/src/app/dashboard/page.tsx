"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Me = { id: number; email: string; full_name: string; role: string };

export default function DashboardHome() {
  const [me, setMe] = useState<Me | null>(null);

  useEffect(() => {
    apiFetch<Me>("/auth/me").then(setMe);
  }, []);

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Overview</h1>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        You are signed in as <span className="font-medium text-zinc-900 dark:text-zinc-200">{me?.email}</span>
        {me ? (
          <>
            {" "}
            with role <span className="font-medium capitalize text-zinc-900 dark:text-zinc-200">{me.role}</span>.
          </>
        ) : null}
      </p>
      <div className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
        <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">Next steps</h2>
        <ul className="mt-3 list-inside list-disc space-y-2 text-sm text-zinc-600 dark:text-zinc-400">
          <li>Recruiters: create a job under Jobs, then attach a test.</li>
          <li>Candidates: upload a resume and browse published jobs.</li>
          <li>Schedule interviews from the Interviews section once jobs exist.</li>
        </ul>
      </div>
    </div>
  );
}
