// In dev with Vite proxy or production with nginx, relative requests '/api' are preferred
const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')

class ApiError extends Error {
  constructor(message) {
    super(message)
    this.name = 'ApiError'
  }
}

async function requestJson(url, options) {
  let res
  try {
    res = await fetch(url, options)
  } catch (err) {
    throw new ApiError(`Network request failed: ${err.message}`)
  }

  const text = await res.text()
  let data

  try {
    data = text ? JSON.parse(text) : null
  } catch {
    const contentType = res.headers.get('content-type') || 'unknown content type'
    const preview = text.trim().slice(0, 100).replace(/\s+/g, ' ')
    throw new ApiError(
      `API returned non-JSON response (${res.status} ${res.statusText}, ${contentType}): ${preview || '<empty response>'}`
    )
  }

  if (!res.ok) {
    const message = data?.error || data?.message || `Request failed (${res.status})`
    throw new ApiError(message)
  }

  return data
}

function postChallenge(path, body) {
  const url = `${API_BASE}/api/challenge/${path}`
  return requestJson(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function runErrorBased(mode, filmId) {
  return postChallenge('error-based', { mode, product_id: filmId })
}

export function runUnionBased(mode, search) {
  return postChallenge('union-based', { mode, search })
}

export function runBlindBoolean(mode, email, lastName) {
  return postChallenge('blind-boolean', { mode, email, last_name: lastName })
}

export function runBlindTime(mode, email) {
  return postChallenge('blind-time', { mode, email })
}

export async function fetchChallenges() {
  return requestJson(`${API_BASE}/api/challenges`)
}

export async function fetchHealth() {
  return requestJson(`${API_BASE}/api/health`)
}

export async function fetchSchema() {
  return requestJson(`${API_BASE}/api/schema`)
}

