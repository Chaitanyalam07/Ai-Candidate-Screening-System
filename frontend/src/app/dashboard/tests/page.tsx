"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Job = { id: number; title: string };
type TestRow = { id: number; title: string; job_id: number; is_active: boolean };

export default function TestsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobId, setJobId] = useState<number | "">("");
  const [tests, setTests] = useState<TestRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Job[]>("/api/v1/jobs", { auth: false }).then(setJobs);
  }, []);

  useEffect(() => {
    if (jobId === "") {
      setTests([]);
      return;
    }
    apiFetch<TestRow[]>(`/api/v1/tests/job/${jobId}`)
      .then(setTests)
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load tests"));
  }, [jobId]);

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Tests</h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Select a published job to list assessments. Recruiters create tests via the API; this UI lists them for
          validation.
        </p>
      </div>
      <div className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
        <label htmlFor="job" className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
          Job
        </label>
        <select
          id="job"
          className="mt-2 w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm dark:border-zinc-700 dark:bg-zinc-900"
          value={jobId}
          onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : "")}
        >
          <option value="">Choose a job…</option>
          {jobs.map((j) => (
            <option key={j.id} value={j.id}>
              {j.title}
            </option>
          ))}
        </select>
      </div>
      {jobId !== "" ? (
        <div className="rounded-2xl border border-zinc-200 bg-white p-4 text-sm text-zinc-700 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-300">
          <p className="mb-3">No test appears? That means this job has no saved assessment yet.</p>
          <Link
            href={`/dashboard/tests/${jobId}`}
            className="inline-flex rounded-full bg-emerald-900 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-800 dark:bg-emerald-400 dark:text-zinc-900 dark:hover:bg-emerald-300"
          >
            Start assessment for this job
          </Link>
        </div>
      ) : null}
      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      <ul className="space-y-3">
        {jobId !== "" && tests.length === 0 && !error ? (
          <li className="text-sm text-zinc-500">No saved tests are available for this job yet.</li>
        ) : tests.length === 0 ? (
          <li className="text-sm text-zinc-500">Pick a job to see its tests.</li>
        ) : (
          tests.map((t) => (
            <li
              key={t.id}
              className="flex items-center justify-between rounded-2xl border border-zinc-200 px-4 py-3 dark:border-zinc-800"
            >
              <div>
                <p className="font-medium text-zinc-900 dark:text-zinc-50">{t.title}</p>
                <p className="text-xs text-zinc-500">Test #{t.id}</p>
              </div>
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                  t.is_active
                    ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200"
                    : "bg-zinc-100 text-zinc-600 dark:bg-zinc-900"
                }`}
              >
                {t.is_active ? "active" : "inactive"}
              </span>
            </li>
          ))
        )}
      </ul>
    </div>
  );
}
