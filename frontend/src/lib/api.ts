/** Lớp bọc fetch duy nhất của frontend. Không hardcode URL backend: dùng proxy `/api`. */

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown

  constructor(status: number, code: string, message: string, details: unknown = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

const NETWORK_ERROR_MESSAGE = 'Không kết nối được backend (:8000)'
/** Proxy của Vite trả các mã này (body rỗng) khi backend tắt; backend không tự trả chúng. */
const GATEWAY_STATUSES: readonly number[] = [502, 504]

interface ErrorEnvelope {
  error: { code: string; message: string; details?: unknown }
}

function isErrorEnvelope(body: unknown): body is ErrorEnvelope {
  if (typeof body !== 'object' || body === null || !('error' in body)) return false
  const { error } = body as { error: unknown }
  return (
    typeof error === 'object' &&
    error !== null &&
    typeof (error as ErrorEnvelope['error']).code === 'string' &&
    typeof (error as ErrorEnvelope['error']).message === 'string'
  )
}

async function toApiError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => null)
  if (isErrorEnvelope(body)) {
    const { code, message, details } = body.error
    return new ApiError(response.status, code, message, details ?? null)
  }
  if (GATEWAY_STATUSES.includes(response.status)) {
    return new ApiError(response.status, 'NETWORK_ERROR', NETWORK_ERROR_MESSAGE)
  }
  return new ApiError(response.status, 'HTTP_ERROR', `Yêu cầu thất bại (HTTP ${response.status})`)
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', NETWORK_ERROR_MESSAGE)
  }
  if (!response.ok) throw await toApiError(response)
  return (await response.json()) as T
}

export function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  return apiFetch<T>(path, { signal })
}

export function apiPost<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  return apiFetch<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
}

/** Luồng SSE; trình duyệt tự nối lại khi rớt mạng. */
export function openEventStream(path: string): EventSource {
  return new EventSource(path)
}
