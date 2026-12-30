import { Navigate } from 'react-router-dom'
import { useAuthStore } from './auth-store.js'
import toast from 'react-hot-toast'

const RequireAdmin = ({ children }) => {
  const { user, isAuthenticated } = useAuthStore()

  if (!isAuthenticated) {
    toast.error('Please login to continue')
    return <Navigate to="/login" replace />
  }

  if (user?.role !== 'ADMIN') {
    toast.error('Access denied: Admin privileges required')
    return <Navigate to="/dashboard" replace />
  }

  return children
}

export default RequireAdmin
