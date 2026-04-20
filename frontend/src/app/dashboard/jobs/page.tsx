"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, getCurrentUser } from "@/lib/api";

type Job = {
  id: number;
  title: string;
  description: string;
  skills: string[];
  location: string | null;
  employment_type: string | null;
  status: string;
};

type User = {
  id: number;
  email: string;
  full_name: string;
  role: "candidate" | "recruiter" | "admin";
};

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [mine, setMine] = useState<Job[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<"published" | "mine">("published");
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    apiFetch<Job[]>("/api/v1/jobs", { auth: false })
      .then(setJobs)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load jobs"));
  }, []);

  useEffect(() => {
    apiFetch<Job[]>("/api/v1/jobs/mine")
      .then(setMine)
      .catch(() => setMine([]));
  }, []);

  useEffect(() => {
    getCurrentUser()
      .then(setUser)
      .catch(() => setUser(null));
  }, []);

  const list = tab === "published" ? jobs : mine;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Jobs</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400">Published listings and your drafts (recruiters).</p>
        </div>
        {user?.role === "recruiter" && (
          <Link
            href="/dashboard/jobs/new"
            className="rounded-full bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-white"
          >
            Post Job
          </Link>
        )}
        <div className="flex rounded-full border border-zinc-200 p-1 dark:border-zinc-800">
          <button
            type="button"
            onClick={() => setTab("published")}
            className={`rounded-full px-4 py-1.5 text-sm font-medium ${
              tab === "published"
                ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
                : "text-zinc-600 dark:text-zinc-400"
            }`}
          >
            Open roles
          </button>
          <button
            type="button"
            onClick={() => setTab("mine")}
            className={`rounded-full px-4 py-1.5 text-sm font-medium ${
              tab === "mine"
                ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
                : "text-zinc-600 dark:text-zinc-400"
            }`}
          >
            My jobs
          </button>
        </div>
      </div>
      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      <ul className="space-y-3">
        {list.length === 0 ? (
          <li className="rounded-2xl border border-dashed border-zinc-300 p-8 text-center text-sm text-zinc-500 dark:border-zinc-700">
            No jobs in this view yet.
          </li>
        ) : (
          list.map((job) => (
            <li
              key={job.id}
              className="rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-950"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <h2 className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">{job.title}</h2>
                <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-xs font-medium uppercase text-zinc-700 dark:bg-zinc-900 dark:text-zinc-300">
                  {job.status}
                </span>
              </div>
              <p className="mt-2 line-clamp-3 text-sm text-zinc-600 dark:text-zinc-400">{job.description}</p>
              {job.skills.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {job.skills.map((skill) => (
                    <span
                      key={skill}
                      className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-700 dark:bg-emerald-900 dark:text-emerald-300"
                    >
                      {skill}
                    </span>
                  ))}
                </div>
              )}
              <p className="mt-3 text-xs text-zinc-500">
                {[job.location, job.employment_type].filter(Boolean).join(" · ") || "Details in description"}
              </p>
              {user?.role === "candidate" && job.status === "published" && (
                <div className="mt-3">
                  <Link
                    href={`/dashboard/tests/${job.id}`}
                    className="rounded-full bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
                  >
                    Take Test
                  </Link>
                </div>
              )}
            </li>
          ))
        )}
      </ul>
    </div>
  );
}
