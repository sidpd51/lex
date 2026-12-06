export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = "ApiError"
    this.status = status
  }
}

/** Calls the LexWorkspace API (proxied to FastAPI by Vite in dev) with the user's access token. */
export async function apiGet<T>(path: string, accessToken: string): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api/v1${path}`, {
      headers: { Authorization: `Bearer ${accessToken}`, Accept: "application/json" },
    })
  } catch {
    throw new ApiError(0, "Can't reach the LexWorkspace API. Is the backend running?")
  }
  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = (await response.json()) as { detail?: string }
      if (typeof body.detail === "string") detail = body.detail
    } catch {
      // Non-JSON error body (e.g. proxy error page): keep the status text.
    }
    throw new ApiError(response.status, detail || `Request failed (${response.status})`)
  }
  return (await response.json()) as T
}
