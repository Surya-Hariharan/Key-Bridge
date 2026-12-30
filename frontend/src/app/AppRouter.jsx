import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from '../features/auth/auth-store.js'
import { useThemeStore } from './theme-store.js'

// Pages
import LandingPage from '../features/landing/LandingPage.jsx'
import SignInPage from '../features/auth/SignInPage.jsx'
import PasswordResetPage from '../features/auth/PasswordResetPage.jsx'
import RegistrationPage from '../features/auth/RegistrationPage.jsx'
import TransferDashboardPage from '../features/transfers/pages/TransferDashboardPage.jsx'
import TransfersPage from '../features/transfers/pages/TransfersPage.jsx'
import ProfilePage from '../features/profile/ProfilePage.jsx'
import AdminDashboard from '../features/admin/AdminDashboard.jsx'
import InterceptXPage from '../features/monitoring/InterceptXPage.jsx'
import NotFoundPage from './NotFoundPage.jsx'

// Components
import RequireSignIn from '../features/auth/RequireSignIn.jsx'
import RequireAdmin from '../features/auth/RequireAdmin.jsx'
import AuthenticatedLayout from './layout/AuthenticatedLayout.jsx'

function AppRouter() {
  const { isAuthenticated, user } = useAuthStore()
  const { theme } = useThemeStore()

  const isAdmin = user?.role === 'ADMIN'

  return (
    <div className={theme}>
      <Routes>
        <Route path='/forgot-password' element={<PasswordResetPage />} />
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
              : <SignInPage />
          }
        />
        <Route
          path="/register"
          element={
            isAuthenticated
              ? <Navigate to={isAdmin ? "/admin/users" : "/dashboard"} />
              : <RegistrationPage />
          }
        />

        {/* Protected routes */}
        <Route element={<RequireSignIn><AuthenticatedLayout /></RequireSignIn>}>
          {/* Normal user routes */}
          <Route path="/dashboard" element={<TransferDashboardPage />} />
          <Route path="/sessions" element={<TransfersPage />} />
          <Route path="/interceptx" element={<RequireAdmin><InterceptXPage /></RequireAdmin>} />
          <Route path="/profile" element={<ProfilePage />} />

          {/* Admin routes */}
          <Route
            path="/admin"
            element={
              <RequireAdmin>
                <Navigate to="/admin/users" replace />
              </RequireAdmin>
            }
          />
          <Route
            path="/admin/users"
            element={
              <RequireAdmin>
                <AdminDashboard activeTab="users" />
              </RequireAdmin>
            }
          />
          <Route
            path="/admin/sessions"
            element={
              <RequireAdmin>
                <AdminDashboard activeTab="sessions" />
              </RequireAdmin>
            }
          />
        </Route>

        {/* 404 */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </div>
  )
}

export default AppRouter
