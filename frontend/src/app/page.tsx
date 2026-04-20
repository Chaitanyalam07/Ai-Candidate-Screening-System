import Link from "next/link";
import { SiteHeader } from "@/components/SiteHeader";

export default function Home() {
  return (
    <div className="flex min-h-full flex-1 flex-col bg-zinc-50 dark:bg-black">
      <SiteHeader />
      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-16 px-4 py-20">
        <section className="max-w-2xl space-y-6">
          <p className="text-sm font-medium uppercase tracking-wide text-emerald-700 dark:text-emerald-400">
            AI hiring system starter
          </p>
          <h1 className="text-4xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50 md:text-5xl">
            Screen candidates, run assessments, and schedule interviews in one place.
          </h1>
          <p className="text-lg leading-relaxed text-zinc-600 dark:text-zinc-400">
            This scaffold wires Next.js to a FastAPI backend with PostgreSQL. Authentication, resume uploads, job
            postings, structured tests, and interview scheduling are ready to extend.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/register"
              className="inline-flex items-center justify-center rounded-full bg-zinc-900 px-6 py-3 text-sm font-medium text-white hover:bg-zinc-800 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-white"
            >
              Create account
            </Link>
            <Link
              href="/dashboard"
              className="inline-flex items-center justify-center rounded-full border border-zinc-300 px-6 py-3 text-sm font-medium text-zinc-900 hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-100 dark:hover:bg-zinc-900"
            >
              Open dashboard
            </Link>
          </div>
        </section>
        <section className="grid gap-6 md:grid-cols-2">
          {[
            { title: "Authentication", body: "JWT-based login and registration with role-aware routes." },
            { title: "Resume upload", body: "Multipart uploads stored on disk, metadata in Postgres." },
            { title: "Job postings", body: "Recruiters publish roles; candidates browse published listings." },
            { title: "Test system", body: "Attach MCQ assessments to jobs; attempts are scored server-side." },
            { title: "Interviews", body: "Schedule and track interviews tied to jobs and candidates." },
            { title: "Scalable layout", body: "Versioned API, service layer hooks, and module-oriented folders." },
          ].map((card) => (
            <div
              key={card.title}
              className="rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm dark:border-zinc-800 dark:bg-zinc-950"
            >
              <h2 className="text-base font-semibold text-zinc-900 dark:text-zinc-50">{card.title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-zinc-600 dark:text-zinc-400">{card.body}</p>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
