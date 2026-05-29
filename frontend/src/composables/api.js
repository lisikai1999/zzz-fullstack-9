import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000,
})

export async function calculateIsochrone(origin, profile, durationMinutes) {
  const { data } = await api.post('/api/isochrone', {
    origin,
    profile,
    duration_minutes: durationMinutes,
  })
  return data
}

export async function evaluateSite(params) {
  const { data } = await api.post('/api/evaluate', params)
  return data
}

export async function batchSelect(params) {
  const { data } = await api.post('/api/batch/select', params)
  return data
}

export async function getPOIClusters(bbox, zoom, category = null) {
  const { data } = await api.post('/api/poi/clusters', {
    bbox,
    zoom,
    category,
  })
  return data
}

export async function getCandidates(city = null, district = null) {
  const params = {}
  if (city) params.city = city
  if (district) params.district = district
  const { data } = await api.get('/api/candidates', { params })
  return data
}

export async function createCandidate(candidate) {
  const { data } = await api.post('/api/candidates', candidate)
  return data
}

export async function deleteCandidate(id) {
  const { data } = await api.delete(`/api/candidates/${id}`)
  return data
}

export async function getIsochronePresets() {
  const { data } = await api.get('/api/isochrone/presets')
  return data.presets
}
