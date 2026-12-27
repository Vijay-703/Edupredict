import axios from 'axios'
import { useEffect, useState } from 'react'

const api = axios.create({ baseURL: '/api' })
api.interceptors.request.use(c => {
  const token = sessionStorage.getItem('token')
  if (token) c.headers.Authorization = `Bearer ${token}`
  return c
})
api.interceptors.response.use(r => r, e => {
  if (e.response?.status === 401 && sessionStorage.getItem('token')) {
    sessionStorage.removeItem('token')
    location.href = '/login'
  }
  return Promise.reject(e)
})

export const message = e => {
  const d = e.response?.data?.detail
  return Array.isArray(d) ? d.map(x => x.msg).join(', ') : d || e.message
}

export function useData(url) {
  const [state, set] = useState({ loading: true })
  const [version, setVersion] = useState(0)
  useEffect(() => {
    let active = true
    api.get(url)
      .then(r => active && set({ data: r.data }))
      .catch(e => active && set({ error: message(e) }))
    return () => { active = false }
  }, [url, version])
  return { ...state, reload: () => setVersion(v => v + 1) }
}

export default api
