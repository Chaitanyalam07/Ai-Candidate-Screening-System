"use client";

import { FormEvent, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Job = {
  id: number;
  title: string;
  skills: string[];
};

type Resume = {
  id: number;
  original_filename: string;
  file_size: number | null;
  score: number | null;
  extracted_text: string | null;
  recommended_role: string | null;
  skills: string[] | null;
  education: string | null;
  experience: string | null;
};

export default function ResumesPage() {
  const [items, setItems] = useState<Resume[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  async function refresh() {
    const data = await apiFetch<Resume[]>("/api/v1/resumes");
    setItems(data);
  }

  async function loadJobs() {
    try {
      const data = await apiFetch<Job[]>("/api/v1/jobs");
      setJobs(data);
    } catch {
      setJobs([]);
    }
  }

  useEffect(() => {
    refresh().catch(() => setItems([]));
    loadJobs();
  }, []);

  async function onUpload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setMessage(null);
    const form = e.currentTarget;
    const input = form.elements.namedItem("file") as HTMLInputElement;
    const jobSelect = form.elements.namedItem("job_id") as HTMLSelectElement;
    const file = input.files?.[0];
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    if (jobSelect.value) {
      body.append("job_id", jobSelect.value);
    }
    try {
      await apiFetch<Resume>("/api/v1/resumes", {
        method: "POST",
        auth: true,
        body,
      });
      input.value = "";
      jobSelect.value = "";
      await refresh();
      setMessage("Upload saved. Resume analysis is now available below.");
    } catch (error) {
      console.error(error);
      setMessage(error instanceof Error ? `Upload failed: ${error.message}` : "Upload failed");
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Resumes</h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">Upload PDF or Word documents (max 10MB).</p>
      </div>
      <form
        onSubmit={onUpload}
        className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">Upload file</label>
            <input
              name="file"
              type="file"
              accept=".pdf,.doc,.docx,.txt"
              className="mt-2 block w-full text-sm text-zinc-600 file:mr-4 file:rounded-lg file:border-0 file:bg-zinc-100 file:px-4 file:py-2 file:text-sm file:font-medium file:text-zinc-900 hover:file:bg-zinc-200 dark:text-zinc-400 dark:file:bg-zinc-900 dark:file:text-zinc-100 dark:hover:file:bg-zinc-800"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300">Match with job (optional)</label>
            <select
              name="job_id"
              className="mt-2 block w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-zinc-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
            >
              <option value="">No job matching</option>
              {jobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title}
                </option>
              ))}
            </select>
          </div>
        </div>
        <button
          type="submit"
          className="mt-4 rounded-full bg-zinc-900 px-5 py-2 text-sm font-medium text-white hover:bg-zinc-800 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-white"
        >
          Upload
        </button>
        {message ? <p className="mt-3 text-sm text-emerald-700 dark:text-emerald-400">{message}</p> : null}
      </form>
      <div>
        <h2 className="text-sm font-semibold text-zinc-900 dark:text-zinc-50">Your files</h2>
        <ul className="mt-3 space-y-2">
          {items.length === 0 ? (
            <li className="text-sm text-zinc-500">No resumes uploaded yet.</li>
          ) : (
            items.map((r) => (
              <li
                key={r.id}
                className="rounded-xl border border-zinc-200 p-4 text-sm dark:border-zinc-800"
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium text-zinc-900 dark:text-zinc-50">{r.original_filename}</span>
                  <span className="text-zinc-500">
                    {r.file_size ? `${(r.file_size / 1024).toFixed(1)} KB` : "—"}
                  </span>
                </div>
                {r.score !== null && (
                  <div className="mt-2">
                    <span className="font-medium text-green-600 dark:text-green-400">Score: {r.score}%</span>
                  </div>
                )}
                {r.recommended_role ? (
                  <div className="mt-2">
                    <span className="font-medium text-zinc-700 dark:text-zinc-300">Recommended role:</span>{" "}
                    <span className="text-zinc-600 dark:text-zinc-400">{r.recommended_role}</span>
                  </div>
                ) : null}
                {r.skills && r.skills.length > 0 && (
                  <div className="mt-2">
                    <span className="font-medium text-zinc-700 dark:text-zinc-300">Skills:</span>{" "}
                    <span className="text-zinc-600 dark:text-zinc-400">{r.skills.join(", ")}</span>
                  </div>
                )}
                {r.education && (
                  <div className="mt-1">
                    <span className="font-medium text-zinc-700 dark:text-zinc-300">Education:</span>{" "}
                    <span className="text-zinc-600 dark:text-zinc-400">{r.education}</span>
                  </div>
                )}
                {r.experience && (
                  <div className="mt-1">
                    <span className="font-medium text-zinc-700 dark:text-zinc-300">Experience:</span>{" "}
                    <span className="text-zinc-600 dark:text-zinc-400">{r.experience}</span>
                  </div>
                )}
                {r.extracted_text ? (
                  <div className="mt-4 rounded-2xl border border-zinc-200 bg-zinc-50 p-4 text-sm text-zinc-700 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-200">
                    <div className="font-medium text-zinc-900 dark:text-zinc-50">Resume analysis</div>
                    <p className="mt-2 whitespace-pre-wrap">{r.extracted_text}</p>
                  </div>
                ) : null}
              </li>
            ))
          )}
        </ul>
      </div>
    </div>
  );
}
