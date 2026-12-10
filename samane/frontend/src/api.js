// لایه ارتباط با API — توکن در localStorage
const TOKEN_KEY = 'samane_token'

export function getToken() { return localStorage.getItem(TOKEN_KEY) || '' }
export function setToken(t) { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) }

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status }
}

export async function api(path, { method = 'GET', body } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers['Authorization'] = 'Bearer ' + token
  const res = await fetch(path, {
    method, headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  let data = null
  try { data = await res.json() } catch { /* پاسخ غیر JSON */ }
  if (!res.ok) {
    const msg = (data && data.detail) || `خطای ${res.status}`
    throw new ApiError(res.status, typeof msg === 'string' ? msg : JSON.stringify(msg))
  }
  return data
}

export async function login(username, password) {
  const data = await api('/api/auth/login', { method: 'POST', body: { username, password } })
  setToken(data.token)
  return data.user
}

export function me() { return api('/api/auth/me') }
