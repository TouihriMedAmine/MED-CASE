const TOKEN = 'medcase_token'
const USER = 'medcase_user'

export function getToken() {
  return localStorage.getItem(TOKEN)
}

export function loadUser() {
  try {
    return JSON.parse(localStorage.getItem(USER) || 'null')
  } catch {
    return null
  }
}

export function saveSession(data) {
  localStorage.setItem(TOKEN, data.access)
  localStorage.setItem(USER, JSON.stringify(data.user))
}

export function clearSession() {
  localStorage.removeItem(TOKEN)
  localStorage.removeItem(USER)
}

export async function api(path, { method = 'GET', body } = {}) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const error = new Error(data.detail || 'Une erreur est survenue.')
    error.status = response.status
    throw error
  }
  return data
}
