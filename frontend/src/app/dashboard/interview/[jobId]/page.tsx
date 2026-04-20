"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { API_BASE, apiFetch, getToken } from "@/lib/api";

type InterviewQuestion = {
  id: number;
  category: string;
  question: string;
};

type InterviewAnswerResponse = {
  session_id: number;
  question_id: number;
  answer_text: string;
  transcription: string | null;
  answer_score: number;
  communication_score: number;
  feedback: string;
};

type InterviewCompleteResponse = {
  session_id: number;
  answer_score: number;
  communication_score: number;
  final_score: number;
  status: string;
  message: string;
};

export default function InterviewPage() {
  const params = useParams();
  const jobId = params.jobId as string;
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [jobRole, setJobRole] = useState<string>("");
  const [questions, setQuestions] = useState<InterviewQuestion[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [result, setResult] = useState<InterviewCompleteResponse | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [questionAudioState, setQuestionAudioState] = useState<"idle" | "speaking" | "ready">("idle");
  const [jarvisState, setJarvisState] = useState<"idle" | "speaking" | "listening">("idle");
  const [cameraActive, setCameraActive] = useState(false);
  const [openCvLoaded, setOpenCvLoaded] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<BlobPart[]>([]);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const cameraStreamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    startInterview().catch(() => setLoading(false));
  }, [jobId]);

  async function startInterview() {
    setLoading(true);
    const token = getToken();
    const res = await fetch(`${API_BASE}/api/v1/interview/start?job_id=${jobId}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) {
      throw new Error("Failed to start interview.");
    }
    const data = await res.json();
    setSessionId(data.session_id);
    setJobRole(data.job_role);
    setQuestions(data.questions);
    setLoading(false);
  }

  async function startRecording() {
    if (!navigator.mediaDevices?.getUserMedia) {
      alert("Microphone access is not available in this browser.");
      return;
    }

    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const recorder = new MediaRecorder(stream);
    audioChunksRef.current = [];

    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) audioChunksRef.current.push(event.data);
    };

    recorder.onstop = () => {
      const blob = new Blob(audioChunksRef.current, { type: "audio/webm" });
      setAudioBlob(blob);
      setAudioUrl(URL.createObjectURL(blob));
      stream.getTracks().forEach((track) => track.stop());
      setIsRecording(false);
      setJarvisState("idle");
    };

    mediaRecorderRef.current = recorder;
    recorder.start();
    setIsRecording(true);
    setJarvisState("listening");
  }

  async function startVideoCall() {
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError("Camera access is not available in this browser.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      cameraStreamRef.current = stream;
      setCameraActive(true);
      setCameraError(null);

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }

      if (openCvLoaded && canvasRef.current && videoRef.current) {
        requestAnimationFrame(processVideoFrame);
      }
    } catch (error) {
      setCameraError("Unable to start camera. Please allow access and try again.");
      console.error(error);
    }
  }

  function chooseJarvisVoice() {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      return null;
    }

    const voices = window.speechSynthesis.getVoices();
    return (
      voices.find((voice) => /jarvis|Google UK English Male|Microsoft David|Microsoft Zira/i.test(voice.name)) ||
      voices[0] ||
      null
    );
  }

  function speakQuestion(question: string) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      setQuestionAudioState("ready");
      return;
    }

    const utterance = new SpeechSynthesisUtterance(`Hello, I'm Jarvis. Here is your next question. ${question}`);
    const voice = chooseJarvisVoice();
    if (voice) utterance.voice = voice;
    utterance.rate = 0.95;
    utterance.pitch = 1.05;
    utterance.onstart = () => {
      setQuestionAudioState("speaking");
      setJarvisState("speaking");
    };
    utterance.onend = () => {
      setQuestionAudioState("ready");
      setJarvisState("idle");
    };

    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  }

  function processVideoFrame() {
    const cv = (window as any).cv;
    const video = videoRef.current;
    const canvas = canvasRef.current;

    if (!cv || !video || !canvas || video.readyState < 2) {
      requestAnimationFrame(processVideoFrame);
      return;
    }

    const ctx = canvas.getContext("2d");
    if (!ctx) {
      requestAnimationFrame(processVideoFrame);
      return;
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    try {
      const src = cv.imread(canvas);
      const dst = new cv.Mat();
      cv.cvtColor(src, dst, cv.COLOR_RGBA2GRAY);
      cv.imshow(canvas, dst);
      src.delete();
      dst.delete();
    } catch (error) {
      console.warn("OpenCV frame processing error:", error);
    }

    requestAnimationFrame(processVideoFrame);
  }

  useEffect(() => {
    if (typeof window === "undefined") return;

    if (typeof (window as any).cv !== "undefined") {
      setOpenCvLoaded(true);
      return;
    }

    const script = document.createElement("script");
    script.src = "https://docs.opencv.org/4.x/opencv.js";
    script.async = true;
    script.onload = () => {
      const cv = (window as any).cv;
      if (cv) {
        if (cv.onRuntimeInitialized) {
          cv.onRuntimeInitialized = () => {
            setOpenCvLoaded(true);
            if (cameraActive && canvasRef.current && videoRef.current) {
              requestAnimationFrame(processVideoFrame);
            }
          };
        } else {
          setOpenCvLoaded(true);
        }
      }
    };
    script.onerror = () => setOpenCvLoaded(false);
    document.body.appendChild(script);

    return () => {
      document.body.removeChild(script);
    };
  }, [cameraActive, openCvLoaded]);

  function stopRecording() {
    if (mediaRecorderRef.current?.state === "recording") {
      mediaRecorderRef.current.stop();
    }
  }

  async function submitAnswer() {
    if (!sessionId || currentIndex >= questions.length) return;

    let recordedBlob = audioBlob;
    if (mediaRecorderRef.current?.state === "recording") {
      recordedBlob = await new Promise<Blob | null>((resolve) => {
        const recorder = mediaRecorderRef.current;
        if (!recorder) return resolve(null);

        const originalOnStop = recorder.onstop?.bind(recorder);
        recorder.onstop = (event) => {
          originalOnStop?.(event);
          const blob = new Blob(audioChunksRef.current, { type: "audio/webm" });
          setAudioBlob(blob);
          setAudioUrl(URL.createObjectURL(blob));
          resolve(blob);
        };
        recorder.stop();
      });
    }

    if (!recordedBlob) {
      alert("Please record your voice answer before submitting.");
      return;
    }

    setSubmitting(true);
    try {
      const currentQuestion = questions[currentIndex];
      const token = getToken();

      const form = new FormData();
      form.append("session_id", sessionId.toString());
      form.append("question_id", currentQuestion.id.toString());
      form.append("audio", recordedBlob, "answer.webm");

      const response = await fetch(`${API_BASE}/api/v1/interview/answer`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        body: form,
      });

      if (!response.ok) {
        const text = await response.text();
        throw new Error(text || "Failed to submit answer.");
      }

      const data = (await response.json()) as InterviewAnswerResponse;
      setFeedback(data.feedback);
      setCurrentIndex((prev) => prev + 1);
      setAudioBlob(null);
      setAudioUrl(null);
      setJarvisState("idle");
    } catch (error) {
      console.error(error);
      alert(error instanceof Error ? error.message : "Submission failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function finishInterview() {
    if (!sessionId) return;
    setSubmitting(true);
    try {
      const data = await apiFetch<InterviewCompleteResponse>("/api/v1/interview/complete", {
        method: "POST",
        json: { session_id: sessionId },
      });
      setResult(data);
    } catch (error) {
      console.error(error);
      alert(error instanceof Error ? error.message : "Failed to complete interview.");
    } finally {
      setSubmitting(false);
    }
  }

  useEffect(() => {
    if (!loading && questions.length > 0 && currentIndex < questions.length) {
      speakQuestion(questions[currentIndex].question);
    }
  }, [loading, questions, currentIndex]);

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8 text-center">
        <p>Preparing your interview...</p>
      </div>
    );
  }

  if (result) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8">
        <div className="rounded-2xl border border-zinc-200 bg-white p-8 dark:border-zinc-800 dark:bg-zinc-950">
          <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Interview Complete</h1>
          <p className="mt-4 text-zinc-600 dark:text-zinc-400">{result.message}</p>
          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-zinc-200 p-4 dark:border-zinc-800">
              <p className="text-sm text-zinc-500">Answer Score</p>
              <p className="mt-2 text-3xl font-semibold text-zinc-900 dark:text-zinc-50">{result.answer_score.toFixed(1)}</p>
            </div>
            <div className="rounded-xl border border-zinc-200 p-4 dark:border-zinc-800">
              <p className="text-sm text-zinc-500">Communication Score</p>
              <p className="mt-2 text-3xl font-semibold text-zinc-900 dark:text-zinc-50">{result.communication_score.toFixed(1)}</p>
            </div>
            <div className="rounded-xl border border-zinc-200 p-4 dark:border-zinc-800 sm:col-span-2">
              <p className="text-sm text-zinc-500">Final Interview Score</p>
              <p className="mt-2 text-4xl font-bold text-blue-600 dark:text-blue-400">{result.final_score.toFixed(1)}</p>
              <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">Status: {result.status}</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const isCompletePhase = currentIndex >= questions.length;
  const currentQuestion = questions[currentIndex];
  const isLastQuestion = currentIndex === questions.length - 1;

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6 rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
        <div className="flex flex-col gap-4 sm:items-center sm:justify-between sm:flex-row">
          <div>
            <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Interview for {jobRole}</h1>
            <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">Voice-only answers in a live interview experience. Jarvis will ask the questions.</p>
          </div>
          <span className="rounded-full border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 dark:border-blue-700 dark:bg-blue-950 dark:text-blue-200">
            {jarvisState === "speaking"
              ? "Jarvis is asking..."
              : jarvisState === "listening"
              ? "Jarvis is listening..."
              : "Jarvis is ready"}
          </span>
        </div>
      </div>

      {isCompletePhase ? (
        <div className="rounded-2xl border border-zinc-200 bg-white p-8 dark:border-zinc-800 dark:bg-zinc-950">
          <p className="text-lg font-medium text-zinc-900 dark:text-zinc-50">All questions submitted.</p>
          <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-400">Click below to finish the interview and calculate your final score.</p>
          <button
            onClick={finishInterview}
            disabled={submitting}
            className="mt-6 rounded-full bg-blue-600 px-6 py-3 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {submitting ? "Finalizing..." : "Finish Interview"}
          </button>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
            <p className="text-xs uppercase tracking-[0.18em] text-zinc-500 dark:text-zinc-400">Question {currentIndex + 1} of {questions.length}</p>
            <p className="mt-3 text-lg font-semibold text-zinc-900 dark:text-zinc-50">{currentQuestion.question}</p>
            <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">Category: {currentQuestion.category}</p>
            <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                The question is spoken aloud as if in a live video interview. Listen first, then speak your answer into the microphone.
              </p>
              <button
                type="button"
                onClick={() => speakQuestion(currentQuestion.question)}
                className="rounded-full border border-zinc-300 bg-white px-4 py-2 text-sm font-medium text-zinc-700 hover:border-zinc-400 hover:bg-zinc-50 dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100 dark:hover:bg-zinc-900"
              >
                Repeat question
              </button>
            </div>
            <p className="mt-2 text-sm text-zinc-500 dark:text-zinc-400">
              {questionAudioState === "speaking"
                ? "Playing question audio..."
                : questionAudioState === "ready"
                ? "Question audio is ready. Start recording when you are ready."
                : "Preparing question audio..."}
            </p>
          </div>

          <div className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-950">
            <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
              <div>
                <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">Live video call</p>
                {cameraActive ? (
                  <div className="mt-4 space-y-4">
                    <video
                      ref={videoRef}
                      muted
                      playsInline
                      className="h-56 w-full rounded-3xl bg-black object-cover"
                    />
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div className="rounded-2xl border border-zinc-200 p-4 dark:border-zinc-700">
                        <p className="text-xs uppercase tracking-[0.18em] text-zinc-500 dark:text-zinc-400">Your camera</p>
                        <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">Your video feed is active so the interview feels like a live conversation.</p>
                      </div>
                      <div className="rounded-2xl border border-zinc-200 p-4 dark:border-zinc-700">
                        <p className="text-xs uppercase tracking-[0.18em] text-zinc-500 dark:text-zinc-400">OpenCV</p>
                        <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
                          {openCvLoaded ? "OpenCV video processing is enabled." : "Loading OpenCV..."}
                        </p>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="mt-4">
                    <button
                      type="button"
                      onClick={startVideoCall}
                      className="rounded-full bg-blue-600 px-5 py-3 text-sm font-medium text-white hover:bg-blue-700"
                    >
                      Start video conference
                    </button>
                    {cameraError ? (
                      <p className="mt-3 text-sm text-red-600 dark:text-red-400">{cameraError}</p>
                    ) : (
                      <p className="mt-3 text-sm text-zinc-500 dark:text-zinc-400">Enable your camera and microphone to begin the live video interview.</p>
                    )}
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-zinc-200 p-4 dark:border-zinc-700">
                <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">Answer recording</p>
                <div className="mt-4 flex flex-col gap-3">
                  <button
                    type="button"
                    onClick={isRecording ? stopRecording : startRecording}
                    className="rounded-full bg-blue-600 px-5 py-3 text-sm font-medium text-white hover:bg-blue-700"
                  >
                    {isRecording ? "Stop recording" : "Record answer"}
                  </button>
                  {audioUrl ? (
                    <audio controls src={audioUrl} className="mt-2 w-full" />
                  ) : null}
                  <p className="text-sm text-zinc-500 dark:text-zinc-400">Record your voice answer and submit it to Jarvis. The system will transcribe and evaluate your response automatically.</p>
                </div>
              </div>
            </div>
            {cameraActive ? (
              <canvas ref={canvasRef} className="mt-6 w-full rounded-3xl border border-zinc-200 bg-black dark:border-zinc-700" />
            ) : null}
          </div>

          {feedback ? (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900 dark:border-emerald-700 dark:bg-emerald-950 dark:text-emerald-200">
              <strong>Feedback:</strong> {feedback}
            </div>
          ) : null}

          <div className="flex flex-col gap-3 sm:flex-row sm:justify-between">
            <button
              onClick={submitAnswer}
              disabled={submitting}
              className="rounded-full bg-zinc-900 px-6 py-3 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-white"
            >
              {submitting ? "Submitting..." : isLastQuestion ? "Submit Final Answer" : "Submit Answer"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
