const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8000/api/v1'
const AUTH_SESSION_STORAGE_KEY = 'edhack_auth_session_v1'

export class ApiError extends Error {
  status: number
  detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL).replace(/\/+$/, '')

async function readResponseBody(response: Response) {
  const contentType = response.headers.get('content-type') ?? ''
  if (contentType.includes('application/json')) {
    return response.json() as Promise<unknown>
  }

  const text = await response.text()
  return text ? { detail: text } : null
}

function formatValidationDetail(detail: unknown): string | null {
  if (!Array.isArray(detail)) return null

  const messages = detail
    .map((item) => {
      if (typeof item !== 'object' || item === null) return null

      const loc =
        'loc' in item && Array.isArray(item.loc)
          ? item.loc
              .filter(
                (part: unknown): part is string | number =>
                  typeof part === 'string' || typeof part === 'number'
              )
              .join('.')
          : 'request'
      const msg = 'msg' in item && typeof item.msg === 'string' ? item.msg : null

      if (!msg) return null
      return `${loc}: ${msg}`
    })
    .filter((message): message is string => Boolean(message))

  return messages.length > 0 ? messages.join(' | ') : null
}

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const savedSession = localStorage.getItem(AUTH_SESSION_STORAGE_KEY)
  const accessToken =
    savedSession ? ((JSON.parse(savedSession) as { accessToken?: string }).accessToken ?? null) : null

  const response = await fetch(`${apiBaseUrl}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      ...(init?.headers ?? {}),
    },
  })

  const body = await readResponseBody(response)

  if (!response.ok) {
    const detail =
      typeof body === 'object' && body !== null && 'detail' in body && typeof body.detail === 'string'
        ? body.detail
        : typeof body === 'object' && body !== null && 'detail' in body
          ? (formatValidationDetail(body.detail) ?? `La API respondio con estado ${response.status}.`)
        : `La API respondio con estado ${response.status}.`
    throw new ApiError(response.status, detail)
  }

  return body as T
}

export { apiBaseUrl }
