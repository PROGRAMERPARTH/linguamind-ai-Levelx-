const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

type Options = RequestInit & { auth?: boolean }

export class APIError extends Error { constructor(public status: number, message: string) { super(message) } }

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  const token = typeof localStorage === 'undefined' ? null : localStorage.getItem('linguamind_access_token')
  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
  const response = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: { ...(!isFormData ? { 'Content-Type': 'application/json' } : {}), ...(options.auth !== false && token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers },
  })
  if (response.status === 204) return undefined as T
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) throw new APIError(response.status, payload.detail || 'Something went wrong. Please try again.')
  return payload as T
}

export async function authenticate(endpoint: '/auth/login' | '/auth/register', body: Record<string, string>) {
  return api<{ access_token: string; refresh_token: string }>(endpoint, { method: 'POST', body: JSON.stringify(body), auth: false })
}
