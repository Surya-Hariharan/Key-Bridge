import { heartbeat } from '../api/heartbeat.js'
import { useAuthStore } from '../features/auth/auth-store.js'

let timer

useAuthStore.subscribe((current, previous) => {
  if (current.user === previous.user) return

  clearInterval(timer)
  if (!current.user) return

  timer = setInterval(async () => {
    const activeTimer = timer
    try {
      await heartbeat()
    } catch (error) {
      console.error('Heartbeat failed:', error.response?.status ?? 'network error')
      if (error.response?.status === 401) clearInterval(activeTimer)
    }
  }, 30000)
})
