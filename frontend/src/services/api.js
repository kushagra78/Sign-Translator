const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api'

const TOKEN_STORAGE_KEY = 'signbridge_auth_token'

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY)
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
  }
}

async function apiRequest(path, options = {}) {
  const token = getStoredToken()
  const headers = { ...(options.headers || {}) }

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  const contentType = response.headers.get('content-type') || ''
  const data = contentType.includes('application/json')
    ? await response.json()
    : { message: await response.text() }

  if (!response.ok) {
    const err = new Error(data.error || data.message || `Request failed (${response.status})`)
    err.status = response.status
    err.data = data
    throw err
  }
  return data
}

export const authApi = {
  register: (payload) =>
    apiRequest('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) =>
    apiRequest('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  logout: () => apiRequest('/auth/logout', { method: 'POST' }),
  me: () => apiRequest('/auth/me'),
  updateProfile: (payload) =>
    apiRequest('/auth/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  changePassword: (payload) =>
    apiRequest('/auth/password', { method: 'PUT', body: JSON.stringify(payload) }),
}

export const gesturesApi = {
  list: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return apiRequest(`/gestures${qs ? `?${qs}` : ''}`)
  },
  getByLabel: (label) => apiRequest(`/gestures/${encodeURIComponent(label)}`),
  learningResources: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return apiRequest(`/learning/resources${qs ? `?${qs}` : ''}`)
  },
}

export const predictApi = {
  status: () => apiRequest('/predict/status'),
  predictFrame: (payload) =>
    apiRequest('/predict', { method: 'POST', body: JSON.stringify(payload) }),
}

export const translationsApi = {
  list: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return apiRequest(`/translations${qs ? `?${qs}` : ''}`)
  },
  create: (payload) =>
    apiRequest('/translations', { method: 'POST', body: JSON.stringify(payload) }),
  remove: (id) => apiRequest(`/translations/${id}`, { method: 'DELETE' }),
  clearAll: () => apiRequest('/translations', { method: 'DELETE' }),
  dashboardSummary: () => apiRequest('/dashboard/summary'),
}

export const adminApi = {
  stats: () => apiRequest('/admin/stats'),
  listGestures: () => apiRequest('/admin/gestures'),
  createGesture: (payload) =>
    apiRequest('/admin/gestures', { method: 'POST', body: JSON.stringify(payload) }),
  updateGesture: (id, payload) =>
    apiRequest(`/admin/gestures/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteGesture: (id) => apiRequest(`/admin/gestures/${id}`, { method: 'DELETE' }),
  listResources: () => apiRequest('/admin/resources'),
  createResource: (payload) =>
    apiRequest('/admin/resources', { method: 'POST', body: JSON.stringify(payload) }),
  updateResource: (id, payload) =>
    apiRequest(`/admin/resources/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteResource: (id) => apiRequest(`/admin/resources/${id}`, { method: 'DELETE' }),
  logs: (limit = 50) => apiRequest(`/admin/logs?limit=${limit}`),
}
