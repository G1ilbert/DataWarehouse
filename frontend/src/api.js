import axios from 'axios'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL,
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' },
})

// catalogs
export const fetchBranches   = () => api.get('/api/branches').then(r => r.data)
export const fetchMenu       = () => api.get('/api/menu').then(r => r.data)
export const fetchChannels   = () => api.get('/api/channels').then(r => r.data)
export const fetchPromotions = () => api.get('/api/promotions').then(r => r.data)

// orders
export const createOrder = (payload) =>
  api.post('/api/orders', payload).then(r => r.data)

export const getOrder = (orderId) =>
  api.get(`/api/orders/${encodeURIComponent(orderId)}`).then(r => r.data)
