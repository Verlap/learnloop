import type { components } from "./schema";

type ErrorBody = components["schemas"]["ErrorResponse"];

/** An error the API answered with. Network failures are not ApiErrors. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly retryAfter?: number,
  ) {
    super(message);
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const isJson = body !== undefined && !(body instanceof FormData);
  const response = await fetch(`/backend${path}`, {
    method,
    // The browser sets the type of a form, because it includes the boundary between its parts.
    headers: isJson ? { "Content-Type": "application/json" } : undefined,
    body: isJson ? JSON.stringify(body) : (body as FormData | undefined),
  });
  if (!response.ok) {
    // A proxy in between may answer with something that is not our JSON.
    const error: Partial<ErrorBody> = await response.json().catch(() => ({}));
    throw new ApiError(
      response.status,
      error.code ?? "UNKNOWN",
      error.message ?? response.statusText,
      error.retryAfter ?? undefined,
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export const api = {
  get: <T>(path: string) => request<T>("GET", path),
  post: <T>(path: string, body?: unknown) => request<T>("POST", path, body),
  delete: (path: string) => request<void>("DELETE", path),
};
