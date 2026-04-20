"use client";

import { FormEvent, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { API_BASE, apiFetch } from "@/lib/api";

type Question = {
  id: number;
  question: string;
  options: string[];
};

type TestResult = {
  score: number;
  status: string;
  message: string;
};

export default function TestPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params.jobId as string;
  
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<TestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [timeLeft, setTimeLeft] = useState(30 * 60); // 30 minutes in seconds

  useEffect(() => {
    loadQuestions();
  }, [jobId]);

  useEffect(() => {
    if (timeLeft > 0 && !result) {
      const timer = setTimeout(() => setTimeLeft(timeLeft - 1), 1000);
      return () => clearTimeout(timer);
    } else if (timeLeft === 0 && !result) {
      handleSubmit();
    }
  }, [timeLeft, result]);

  async function loadQuestions() {
    try {
      const data = await apiFetch<Question[]>(`/api/v1/test/${jobId}`);
      setQuestions(data);
    } catch (error) {
      console.error("Failed to load questions:", error);
    } finally {
      setLoading(false);
    }
  }

  function handleAnswerChange(questionId: number, answer: string) {
    setAnswers(prev => ({
      ...prev,
      [questionId.toString()]: answer
    }));
  }

  async function handleSubmit(e?: FormEvent) {
    if (e) e.preventDefault();
    if (submitting) return;

    setError(null);
    setSubmitting(true);
    try {
      const data = await apiFetch<TestResult>("/api/v1/test/submit", {
        method: "POST",
        json: {
          job_id: parseInt(jobId),
          answers
        }
      });
      setResult(data);
      if (data.status === "pass") {
        window.setTimeout(() => {
          router.push(`/dashboard/interview/${jobId}`);
        }, 1200);
      }
    } catch (error) {
      console.error("Failed to submit test:", error);
      setError(error instanceof Error ? error.message : "Failed to submit test.");
    } finally {
      setSubmitting(false);
    }
  }

  function formatTime(seconds: number): string {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8">
        <div className="text-center">Loading test questions...</div>
      </div>
    );
  }

  if (result) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8">
        <div className="rounded-2xl border border-zinc-200 bg-white p-8 text-center dark:border-zinc-800 dark:bg-zinc-950">
          <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">
            Test Results
          </h1>
          <div className="mt-6">
            <div className="text-6xl font-bold text-blue-600 dark:text-blue-400">
              {result.score.toFixed(1)}%
            </div>
            <div className="mt-2 text-lg font-medium text-zinc-700 dark:text-zinc-300">
              {result.status === "pass" ? "Passed" : "Not Passed"}
            </div>
          </div>
          <p className="mt-4 text-zinc-600 dark:text-zinc-400">
            {result.message}
          </p>
          <button
            onClick={() => window.history.back()}
            className="mt-6 rounded-full bg-zinc-900 px-6 py-2 text-sm font-medium text-white hover:bg-zinc-800 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-white"
          >
            Back to Jobs
          </button>
          {result?.status === "pass" ? (
            <p className="mt-4 text-sm text-emerald-700 dark:text-emerald-300">
              Passing score earned! Redirecting to the interview in a moment...
            </p>
          ) : null}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">
          Technical Assessment
        </h1>
        <div className="text-sm text-zinc-600 dark:text-zinc-400">
          Time remaining: {formatTime(timeLeft)}
        </div>
      </div>
      {error ? (
        <div className="mb-4 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-700 dark:bg-red-950 dark:text-red-200">
          {error}
        </div>
      ) : null}

      <form onSubmit={handleSubmit} className="space-y-8">
        {questions.map((question, index) => (
          <div
            key={question.id}
            className="rounded-xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950"
          >
            <h3 className="text-lg font-medium text-zinc-900 dark:text-zinc-50">
              {index + 1}. {question.question}
            </h3>
            <div className="mt-4 space-y-2">
              {question.options.map((option, optionIndex) => (
                <label key={optionIndex} className="flex items-center">
                  <input
                    type="radio"
                    name={`question-${question.id}`}
                    value={option}
                    checked={answers[question.id.toString()] === option}
                    onChange={(e) => handleAnswerChange(question.id, e.target.value)}
                    className="mr-3 h-4 w-4 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="text-zinc-700 dark:text-zinc-300">{option}</span>
                </label>
              ))}
            </div>
          </div>
        ))}

        <div className="flex justify-center">
          <button
            type="submit"
            disabled={submitting}
            className="rounded-full bg-zinc-900 px-8 py-3 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-white"
          >
            {submitting ? "Submitting..." : "Submit Test"}
          </button>
        </div>
      </form>
    </div>
  );
}