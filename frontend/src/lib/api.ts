function normalizeApiBase(raw: string): string {
  const trimmed = raw.trim().replace(/\/+$/, "");
  if (!trimmed) return "/api/v1";
  return trimmed.endsWith("/api/v1") ? trimmed : `${trimmed}/api/v1`;
}

export function getApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return normalizeApiBase(process.env.NEXT_PUBLIC_API_URL);
  }
  if (typeof window !== "undefined") {
    if (
      (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") &&
      window.location.port === "3000"
    ) {
      return `http://${window.location.hostname}:8000/api/v1`;
    }
    return "/api/v1";
  }
  return process.env.BACKEND_URL ? normalizeApiBase(process.env.BACKEND_URL) : "/api/v1";
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("cp_access_token");
}

export function setTokens(access: string, refresh: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("cp_access_token", access);
  localStorage.setItem("cp_refresh_token", refresh);
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("cp_access_token");
  localStorage.removeItem("cp_refresh_token");
  sessionStorage.removeItem("cp_user_profile");
}

interface ApiFetchOptions extends RequestInit {
  skipAuthRedirect?: boolean;
  includeAuth?: boolean;
}

export async function apiFetch<T>(
  endpoint: string,
  options: ApiFetchOptions = {}
): Promise<T> {
  const { skipAuthRedirect = false, includeAuth = true, ...fetchOptions } = options;
  const token = includeAuth ? getAccessToken() : null;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(fetchOptions.headers as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const normalizedPath = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
  let res: Response;
  try {
    res = await fetch(`${getApiBase()}${normalizedPath}`, {
      ...fetchOptions,
      headers,
    });
  } catch (err) {
    const baseMsg = err instanceof Error ? err.message : "Network error";
    throw new Error(
      `Unable to reach CivicPredict API (${getApiBase()}): ${baseMsg}. Verify backend is running and CORS allows this origin.`
    );
  }

  if (res.status === 401 && !skipAuthRedirect && typeof window !== "undefined") {
    clearTokens();
    if (!window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
    throw new Error("Unauthorized");
  }

  const rawText = await res.text();
  let json: { data?: T; detail?: string; message?: string } | null = null;
  try {
    json = rawText ? (JSON.parse(rawText) as { data?: T; detail?: string; message?: string }) : null;
  } catch {
    json = null;
  }

  if (!res.ok) {
    if (res.status === 404 && getApiBase() === "/api/v1") {
      throw new Error(
        "Backend API not found (404 on /api/v1). Set NEXT_PUBLIC_API_URL to your Render backend URL (e.g. https://<your-service>.onrender.com/api/v1) in Vercel Environment Variables and redeploy."
      );
    }
    throw new Error(
      json?.detail || json?.message || (rawText && rawText.length < 200 ? rawText : `Request failed (${res.status})`)
    );
  }

  if (!json) {
    throw new Error("Invalid server response format");
  }

  return json.data as T;
}

export async function publicApiFetch<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  return apiFetch<T>(endpoint, {
    ...options,
    includeAuth: false,
    skipAuthRedirect: true,
  });
}

export async function apiUpload<T>(endpoint: string, formData: FormData): Promise<T> {
  const token = getAccessToken();
  const headers: Record<string, string> = {};
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const normalizedPath = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
  let res: Response;
  try {
    res = await fetch(`${getApiBase()}${normalizedPath}`, {
      method: "POST",
      headers,
      body: formData,
    });
  } catch (err) {
    const baseMsg = err instanceof Error ? err.message : "Network error";
    throw new Error(`Upload failed to reach CivicPredict API (${getApiBase()}): ${baseMsg}`);
  }

  if (res.status === 401 && typeof window !== "undefined") {
    clearTokens();
    if (!window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
    throw new Error("Unauthorized");
  }

  const rawText = await res.text();
  let json: { data?: T; detail?: string; message?: string } | null = null;
  try {
    json = rawText ? (JSON.parse(rawText) as { data?: T; detail?: string; message?: string }) : null;
  } catch {
    json = null;
  }

  if (!res.ok) {
    throw new Error(
      json?.detail || json?.message || (rawText && rawText.length < 200 ? rawText : `Upload failed (${res.status})`)
    );
  }

  if (!json) {
    throw new Error("Invalid server response format");
  }

  return json.data as T;
}

export function getWebSocketUrl(): string {
  if (process.env.NEXT_PUBLIC_WS_URL) {
    return `${process.env.NEXT_PUBLIC_WS_URL.replace(/\/+$/, "")}/ws/dashboard`;
  }
  if (process.env.NEXT_PUBLIC_API_URL) {
    try {
      const apiUrl = new URL(process.env.NEXT_PUBLIC_API_URL);
      const wsProto = apiUrl.protocol === "https:" ? "wss:" : "ws:";
      return `${wsProto}//${apiUrl.host}/ws/dashboard`;
    } catch {
      // Fall through to browser host logic
    }
  }
  if (typeof window !== "undefined") {
    if (
      (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") &&
      window.location.port === "3000"
    ) {
      return `ws://${window.location.hostname}:8000/ws/dashboard`;
    }
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${window.location.host}/ws/dashboard`;
  }
  return "/ws/dashboard";
}
