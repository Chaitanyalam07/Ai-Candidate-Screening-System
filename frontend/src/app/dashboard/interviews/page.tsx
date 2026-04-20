"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Interview = {
  id: number;
  job_id: number;
  candidate_id: number;
  scheduled_start: string;
  duration_minutes: number;
  status: string;
  meeting_url: string | null;
};

export default function InterviewsPage() {
  const [rows, setRows] = useState<Interview[]>([]);

  useEffect(() => {
    apiFetch<Interview[]>("/api/v1/interviews")
      .then(setRows)
      .catch(() => setRows([]));
  }, []);

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Interviews</h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Recruiters see interviews for their jobs; candidates see their own schedule.
        </p>
      </div>
      <ul className="space-y-3">
        {rows.length === 0 ? (
          <li className="rounded-2xl border border-dashed border-zinc-300 p-8 text-center text-sm text-zinc-500 dark:border-zinc-700">
            No interviews yet. Create jobs and schedule via the API or extend this UI.
          </li>
        ) : (
          rows.map((iv) => (
            <li
              key={iv.id}
              className="rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-950"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-medium text-zinc-900 dark:text-zinc-50">
                  {new Date(iv.scheduled_start).toLocaleString()}
                </p>
                <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-xs font-medium uppercase text-zinc-700 dark:bg-zinc-900 dark:text-zinc-300">
                  {iv.status}
                </span>
              </div>
              <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
                Job #{iv.job_id} · {iv.duration_minutes} min
                {iv.meeting_url ? (
                  <>
                    {" "}
                    ·{" "}
                    <a href={iv.meeting_url} className="text-emerald-700 underline dark:text-emerald-400">
                      Join link
                    </a>
                  </>
                ) : null}
              </p>
            </li>
          ))
        )}
      </ul>
    </div>
  );
}
