import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { FiMail, FiLock, FiEye, FiEyeOff, FiArrowLeft } from 'react-icons/fi'
import { authAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'
import Aurora from '../components/Aurora'
import Logo from '../components/Logo'

const LoginPage = () => {
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()
  const [formData, setFormData] = useState({ email: '', password: '' })
  const [userType, setUserType] = useState('user')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [errors, setErrors] = useState({})

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({ ...prev, [name]: value }))
    // Clear error when user starts typing
    if (errors[name]) {
      setErrors(prev => ({ ...prev, [name]: '' }))
    }
  }

  const validate = () => {
    const newErrors = {}
    if (!formData.email) {
      newErrors.email = 'Email is required'
    } else if (!/\S+@\S+\.\S+/.test(formData.email)) {
      newErrors.email = 'Email is invalid'
    }
    if (!formData.password) {
      newErrors.password = 'Password is required'
    }
    return newErrors
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    const validationErrors = validate()
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors)
      return
    }

    setLoading(true)
    setErrors({}) // Clear previous errors
    
    try {
      const response = await authAPI.login(formData)
      const { access_token, refresh_token, user } = response.data
      setAuth(user, access_token, refresh_token)
      toast.success('✅ Login successful!')
      
      // Redirect admins to admin dashboard, normal users to dashboard
      if (user.role === 'ADMIN') {
        navigate('/admin')
      } else {
        navigate('/dashboard')
      }
    } catch (error) {
      const message = error.response?.data?.error || 'Login failed'
      const requiresVerification = error.response?.data?.requiresVerification
      
      if (requiresVerification) {
        toast.error('❌ ' + message, { 
          duration: 5000,
          position: 'top-center',
          style: {
            background: '#991B1B',
            color: '#FEE2E2',
            border: '2px solid #DC2626',
            borderRadius: '12px',
            padding: '16px',
            fontSize: '14px',
            fontWeight: '600'
          }
        })
        // Redirect to register page with email pre-filled for OTP verification
        navigate('/register', { state: { email: formData.email, needsVerification: true } })
      } else {
        // Show prominent error toast
        toast.error('❌ ' + message, {
          duration: 4000,
          position: 'top-center',
          style: {
            background: '#991B1B',
            color: '#FEE2E2',
            border: '2px solid #DC2626',
            borderRadius: '12px',
            padding: '16px',
            fontSize: '14px',
            fontWeight: '600'
          }
        })
        
        // Set form errors for visual feedback
        if (message.toLowerCase().includes('credentials') || 
            message.toLowerCase().includes('email') || 
            message.toLowerCase().includes('password') ||
            message.toLowerCase().includes('invalid')) {
          setErrors({ 
            email: 'Invalid credentials',
            password: 'Please check your email and password' 
          })
        } else {
          setErrors({ password: message })
        }
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-gray-950 relative overflow-y-auto">
      {/* Aurora Background */}
      <div className="fixed inset-0 z-0">
        <Aurora
          colorStops={["#3A29FF", "#FF94B4", "#FF3232"]}
          blend={0.5}
          amplitude={1.0}
          speed={0.5}
        />
      </div>
      
      {/* Main Content Container */}
      <div className="flex-grow flex items-center justify-center p-4 py-8 relative z-10">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.3 }}
          className="w-full max-w-md"
        >
        {/* Back button */}
        <Link
          to="/"
          className="inline-flex items-center text-white hover:text-purple-400 mb-6 transition-colors"
        >
          <FiArrowLeft className="mr-2" />
          Back to home
        </Link>

        {/* Login card */}
        <div className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl shadow-2xl shadow-purple-500/20 p-8">
          <div className="text-center mb-8">
            <div className="flex items-center justify-center mx-auto mb-4">
              <Logo size="large" />
            </div>
            <h1 className="text-3xl font-bold text-white mb-2">
              Welcome Back
            </h1>
            <p className="text-gray-300">
              Sign in to your account to continue
            </p>
          </div>

          {/* User Type Selection */}
          <div className="mb-6">
            <label className="block text-sm font-medium text-white mb-3">
              Login As
            </label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setUserType('user')}
                className={`py-3 px-4 rounded-lg border-2 transition-all font-medium ${
                  userType === 'user'
                    ? 'border-purple-500 bg-purple-500/20 text-white shadow-lg shadow-purple-500/30'
                    : 'border-purple-500/30 bg-gray-800/40 text-gray-300 hover:border-purple-500/50 hover:bg-purple-500/10'
                }`}
              >
                User
              </button>
              <button
                type="button"
                onClick={() => setUserType('admin')}
                className={`py-3 px-4 rounded-lg border-2 transition-all font-medium ${
                  userType === 'admin'
                    ? 'border-pink-500 bg-pink-500/20 text-white shadow-lg shadow-pink-500/30'
                    : 'border-pink-500/30 bg-gray-800/40 text-gray-300 hover:border-pink-500/50 hover:bg-pink-500/10'
                }`}
              >
                Admin
              </button>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Email field */}
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-white mb-2">
                Email Address
              </label>
              <div className="relative">
                <FiMail className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
                <input
                  type="email"
                  id="email"
                  name="email"
                  value={formData.email}
                  onChange={handleChange}
                  className={`w-full pl-12 pr-4 py-3 bg-gray-800/60 border-2 rounded-lg text-white placeholder-gray-400 focus:outline-none transition-all ${
                    errors.email
                      ? 'border-red-500 focus:border-red-400 focus:ring-2 focus:ring-red-500/50'
                      : 'border-purple-500/30 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50'
                  }`}
                  placeholder="you@example.com"
                  autoComplete="email"
                />
              </div>
              {errors.email && (
                <motion.p
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mt-1 text-sm text-red-400"
                >
                  {errors.email}
                </motion.p>
              )}
            </div>

            {/* Password field */}
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-white mb-2">
                Password
              </label>
              <div className="relative">
                <FiLock className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  id="password"
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  className={`w-full pl-12 pr-12 py-3 bg-gray-800/60 border-2 rounded-lg text-white placeholder-gray-400 focus:outline-none transition-all ${
                    errors.password
                      ? 'border-red-500 focus:border-red-400 focus:ring-2 focus:ring-red-500/50'
                      : 'border-purple-500/30 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50'
                  }`}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-4 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-purple-400 transition-colors"
                >
                  {showPassword ? <FiEyeOff /> : <FiEye />}
                </button>
              </div>
              {errors.password && (
                <motion.p
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mt-1 text-sm text-red-400"
                >
                  {errors.password}
                </motion.p>
              )}
            </div>

            {/* Forgot password */}
            <div className="flex items-center justify-between">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  className="w-4 h-4 text-purple-500 bg-gray-800/60 border-purple-500/30 rounded focus:ring-purple-500/50"
                />
                <span className="ml-2 text-sm text-gray-300">
                  Remember me
                </span>
              </label>
              <Link
                to="/forgot-password"
                className="text-sm text-purple-400 hover:text-purple-300 transition-colors"
              >
                Forgot password?
              </Link>
            </div>

            {/* Submit button */}
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-purple-500/50 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
            >
              {loading ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-2 border-white border-t-transparent mr-2" />
                  Signing in as {userType === 'admin' ? 'Admin' : 'User'}...
                </>
              ) : (
                `Sign In as ${userType === 'admin' ? 'Admin' : 'User'}`
              )}
            </button>
          </form>

          {/* Register link */}
          <div className="mt-6 text-center">
            <p className="text-gray-300">
              Don't have an account?{' '}
              <Link
                to="/register"
                className="text-purple-400 hover:text-purple-300 font-medium transition-colors"
              >
                Sign up
              </Link>
            </p>
            <div className="mt-3 pt-3 border-t border-purple-500/20">
              <Link
                to="/register"
                className="inline-flex items-center px-4 py-2 bg-purple-500/10 border border-purple-500/30 rounded-lg text-purple-400 hover:bg-purple-500/20 hover:border-purple-500/50 font-medium transition-all"
              >
                Register Here →
              </Link>
            </div>
          </div>
        </div>
        </motion.div>
      </div>

      {/* Footer */}
      <footer className="bg-gray-950/60 backdrop-blur-xl text-gray-400 py-12 px-4 sm:px-6 lg:px-8 border-t border-purple-500/20 relative z-10 mt-auto">
        <div className="max-w-7xl mx-auto text-center">
          <div className="flex items-center justify-center mb-4">
            <Logo size="small" />
            <span className="ml-3 text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">Key-Bridge</span>
          </div>
          <p className="mb-4 text-gray-300">
            Secure file transfer with end-to-end encryption
          </p>
          <p className="text-sm text-gray-400">
            © 2025 Key-Bridge. All rights reserved.
          </p>
        </div>
      </footer>
    </div>
  )
}

export default LoginPage
