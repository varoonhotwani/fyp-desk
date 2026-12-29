import type { Session } from "./types";

// The access token stays in memory only, so it is gone when the tab closes.
// The refresh token is an HttpOnly cookie that this code cannot read.
let accessToken: string | null = null;
let refreshing: Promise<Session | null> | null = null;
let onSessionEnd = () => {};

export class ApiError extends Error {}

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function setSessionEndHandler(handler: () => void) {
  onSessionEnd = handler;
}

/** Ask for a new access token. Calls made at the same time share one request. */
export function refreshSession(): Promise<Session | null> {
  refreshing ??= fetch("/api/auth/refresh", { method: "POST" })
    .then(async (response) => {
      if (!response.ok) return null;
      const session = (await response.json()) as Session;
      accessToken = session.access_token;
      return session;
    })
    .catch(() => null)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

async function send(method: string, path: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {};
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  try {
    return await fetch(`/api${path}`, { method, headers, body: JSON.stringify(body) });
  } catch {
    throw new ApiError("The server cannot be reached. Check your connection and try again.");
  }
}

async function request(method: string, path: string, body?: unknown): Promise<Response> {
  let response = await send(method, path, body);
  if (response.status === 401 && accessToken) {
    // The access token has probably expired. Renew it once and repeat the call.
    if (await refreshSession()) response = await send(method, path, body);
    else {
      accessToken = null;
      onSessionEnd();
    }
  }
  if (!response.ok) throw new ApiError(await readError(response));
  return response;
}

async function readError(response: Response): Promise<string> {
  const data = await response.json().catch(() => null);
  if (typeof data?.detail === "string") return data.detail;
  if (Array.isArray(data?.detail)) {
    // Validation errors: one line for each field
    return data.detail
      .map((e: { loc: string[]; msg: string }) => {
        const message = e.msg.replace("Value error, ", "");
        if (e.loc.length < 2) return message; // the rule is about the whole form, not one field
        const field = String(e.loc.at(-1)).replaceAll("_", " ");
        return `${field[0]?.toUpperCase()}${field.slice(1)}: ${message}`;
      })
      .join("\n");
  }
  return "Something went wrong on the server. Try again in a minute.";
}

async function json<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await request(method, path, body);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export const api = {
  get: <T>(path: string) => json<T>("GET", path),
  post: <T = void>(path: string, body?: unknown) => json<T>("POST", path, body),
  put: <T = void>(path: string, body: unknown) => json<T>("PUT", path, body),
  patch: <T = void>(path: string, body: unknown) => json<T>("PATCH", path, body),
  delete: (path: string) => json<void>("DELETE", path),
  blob: async (path: string) => (await request("GET", path)).blob(),
};
