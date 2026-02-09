import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/authStore'
import { useThemeStore } from './store/themeStore'

// Pages
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import Dashboard from './pages/Dashboard'
import SessionsPage from './pages/SessionsPage'
import Profile from './pages/Profile'
import AdminDashboard from './pages/AdminDashboard'
import InterceptXPage from './pages/InterceptXPage'
import NotFoundPage from './pages/NotFoundPage'

// Components
import ProtectedRoute from './components/ProtectedRoute'
import AdminRoute from './components/AdminRoute'
import Layout from './components/Layout'

function App() {
  const { isAuthenticated, user } = useAuthStore()
  const { theme } = useThemeStore()

  const isAdmin = user?.role === 'ADMIN'

  return (
    <div className={theme}>
      <Routes>
        {/* Public routes */}
        <Route 
          path="/" 
          element={<LandingPage />} 
        />
        <Route 
          path="/login" 
          element={
            isAuthenticated 
              ? <Navigate to={isAdmin ? "/admin/users" : "/dashboard"} /> 
              : <LoginPage />
          } 
        />
        <Route 
          path="/register" 
          element={
            isAuthenticated 
              ? <Navigate to={isAdmin ? "/admin/users" : "/dashboard"} /> 
              : <RegisterPage />
          } 
        />
        
        {/* Protected routes */}
        <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
          {/* Normal user routes */}
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/sessions" element={<SessionsPage />} />
          <Route path="/interceptx" element={<InterceptXPage />} />
          <Route path="/profile" element={<Profile />} />
          
          {/* Admin routes */}
          <Route 
            path="/admin" 
            element={
              <AdminRoute>
                <Navigate to="/admin/users" replace />
              </AdminRoute>
            } 
          />
          <Route 
            path="/admin/users" 
            element={
              <AdminRoute>
                <AdminDashboard activeTab="users" />
              </AdminRoute>
            } 
          />
          <Route 
            path="/admin/sessions" 
            element={
              <AdminRoute>
                <AdminDashboard activeTab="sessions" />
              </AdminRoute>
            } 
          />
        </Route>
        
        {/* 404 */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </div>
  )
}

export default App
