const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

function buildApiUrl(path: string) {
  if (path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }
  return `${API_BASE}${path}`;
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("access_token");
}

export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token === null) window.localStorage.removeItem("access_token");
  else window.localStorage.setItem("access_token", token);
}

type FetchOptions = RequestInit & { json?: unknown; auth?: boolean };

export type AuthUser = {
  id: number;
  email: string;
  full_name: string;
  role: "candidate" | "recruiter" | "admin";
  created_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: AuthUser;
};

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { json, auth = true, headers: initHeaders, ...rest } = options;
  const headers = new Headers(initHeaders);
  if (json !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  const token = auth ? getToken() : null;
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(buildApiUrl(path), {
    mode: "cors",
    credentials: "omit",
    ...rest,
    headers,
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });

  if (!res.ok) {
    const text = await res.text();
    let detail = text;
    try {
      const parsed = JSON.parse(text) as { detail?: unknown };
      const d = parsed.detail;
      if (typeof d === "string") detail = d;
      else if (Array.isArray(d)) detail = d.map((x) => String(x)).join(", ");
    } catch {
      /* ignore */
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export async function signupRequest(input: {
  name: string;
  email: string;
  password: string;
  role: "candidate" | "recruiter";
}) {
  return apiFetch<AuthResponse>("/auth/signup", {
    method: "POST",
    auth: false,
    json: input,
  });
}

export async function loginRequest(email: string, password: string) {
  return apiFetch<AuthResponse>("/auth/login", {
    method: "POST",
    auth: false,
    json: { email, password },
  });
}

export async function getCurrentUser() {
  return apiFetch<AuthUser>("/auth/me");
}

export { API_BASE };
