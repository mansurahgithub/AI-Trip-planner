import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
})

export const planTrip = async (tripData) => {
  const { data } = await api.post('/plan-trip', tripData)
  return data
}

export const getStatus = async (sessionId) => {
  const { data } = await api.get(`/status/${sessionId}`)
  return data
}

export const getFullPlan = async (sessionId) => {
  const { data } = await api.get(`/full-plan/${sessionId}`)
  return data
}

export const getPdfUrl = (sessionId) => `${API_BASE}/download-pdf/${sessionId}`

export const checkHealth = async () => {
  const { data } = await api.get('/health')
  return data
}
