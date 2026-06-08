// Fetch wrapper around the FastAPI backend (auth disabled for now).
// In dev, Vite proxies /api -> http://localhost:8000 (see vite.config.js).
const base = import.meta.env.VITE_API_BASE || ''

async function get(path) {
  const res = await fetch(base + path)
  if (!res.ok) throw new Error(`${path} -> ${res.status}`)
  return res.json()
}

export const api = {
  summary: () => get('/api/metrics/summary'),
  byModel: () => get('/api/metrics/by-model'),
  daily: (days = 14) => get(`/api/metrics/daily?days=${days}`),
  sessions: () => get('/api/sessions'),
  activity: (limit = 25) => get(`/api/activity?limit=${limit}`),
  credits: () => get('/api/credits'),
}
