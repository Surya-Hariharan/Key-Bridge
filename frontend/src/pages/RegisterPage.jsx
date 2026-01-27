import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { FiMail, FiLock, FiEye, FiEyeOff, FiArrowLeft, FiCheck, FiX } from 'react-icons/fi'
import { authAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'
import Aurora from '../components/Aurora'
import Logo from '../components/Logo'

const RegisterPage = () => {
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()
  const [step, setStep] = useState(1) // 1: Email & Name, 2: Password, 3: OTP
  const [formData, setFormData] = useState({ name: '', email: '', password: '', confirmPassword: '', otp: '' })
  const [userType, setUserType] = useState('user')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [errors, setErrors] = useState({})
  const [otpSent, setOtpSent] = useState(false)
  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({ ...prev, [name]: value }))
    if (errors[name]) {
      setErrors(prev => ({ ...prev, [name]: '' }))
    }
  }

  const validateEmail = () => {
    const newErrors = {}
    if (!formData.name) {
      newErrors.name = 'Name is required'
    } else if (formData.name.trim().length < 2) {
      newErrors.name = 'Name must be at least 2 characters'
    }
    if (!formData.email) {
      newErrors.email = 'Email is required'
    } else if (!/^[a-z0-9][a-z0-9.+_-]*[a-z0-9]@gmail\.com$|^[a-z0-9]@gmail\.com$/i.test(formData.email)) {
      newErrors.email = 'Please enter a valid Gmail address (e.g., user@gmail.com)'
    } else if (formData.email.includes('..')) {
      newErrors.email = 'Email cannot contain consecutive dots'
    } else if (/@gmoal\.com|@gmial\.com|@gmai\.com/.test(formData.email)) {
      newErrors.email = 'Did you mean @gmail.com?'
    }
    return newErrors
  }

  const validatePassword = () => {
    const newErrors = {}
    if (!formData.password) {
      newErrors.password = 'Password is required'
    } else if (formData.password.length < 8) {
      newErrors.password = 'Password must be at least 8 characters'
    }
    if (!formData.confirmPassword) {
      newErrors.confirmPassword = 'Please confirm your password'
    } else if (formData.password !== formData.confirmPassword) {
      newErrors.confirmPassword = 'Passwords do not match'
    }
    return newErrors
  }

  const getPasswordStrength = () => {
    const password = formData.password
    if (!password) return { score: 0, label: '', color: '' }

    let score = 0
    if (password.length >= 8) score++
    if (password.length >= 12) score++
    if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score++
    if (/\d/.test(password)) score++
    if (/[^a-zA-Z0-9]/.test(password)) score++

    const strength = [
      { score: 0, label: 'Very Weak', color: 'bg-red-500' },
      { score: 1, label: 'Weak', color: 'bg-orange-500' },
      { score: 2, label: 'Fair', color: 'bg-yellow-500' },
      { score: 3, label: 'Good', color: 'bg-blue-500' },
      { score: 4, label: 'Strong', color: 'bg-green-500' },
      { score: 5, label: 'Very Strong', color: 'bg-green-600' },
    ]

    return strength[score]
  }

  const passwordRequirements = [
    { test: (p) => p.length >= 8, label: 'At least 8 characters' },
    { test: (p) => /[a-z]/.test(p) && /[A-Z]/.test(p), label: 'Upper and lowercase letters' },
    { test: (p) => /\d/.test(p), label: 'At least one number' },
    { test: (p) => /[^a-zA-Z0-9]/.test(p), label: 'At least one special character' },
  ]

  const handleNext = () => {
    if (step === 1) {
      const validationErrors = validateEmail()
      if (Object.keys(validationErrors).length > 0) {
        setErrors(validationErrors)
        return
      }
      setStep(2)
    } else if (step === 2) {
      const validationErrors = validatePassword()
      if (Object.keys(validationErrors).length > 0) {
        setErrors(validationErrors)
        return
      }
      // Proceed to register and send OTP
      handleRegister()
    }
  }

  const handleRegister = async () => {
    setLoading(true)
    try {
      const response = await authAPI.register({
        name: formData.name,
        email: formData.email,
        password: formData.password,
        role: userType === 'admin' ? 'ADMIN' : 'NORMAL_USER',
      })

      if (response.data.requiresVerification) {
        setOtpSent(true)
        setStep(3) // Move to OTP verification step
        toast.success('OTP sent to your email. Please check your inbox.')
      } else {
        // Fallback if no OTP required
        toast.success('Registration successful!')
        navigate('/login')
      }
    } catch (error) {
      const message = error.response?.data?.error || 'Registration failed'
      toast.error(message)
      if (message.includes('email') || message.includes('Gmail')) {
        setStep(1)
        setErrors({ email: message })
      }
    } finally {
      setLoading(false)
    }
  }

  const handleResendOTP = async () => {
    setLoading(true)
    try {
      await authAPI.resendOTP({ email: formData.email })
      toast.success('New OTP sent to your email')
    } catch (error) {
      toast.error(error.response?.data?.error || 'Failed to resend OTP')
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyOTP = async () => {
    if (!formData.otp || formData.otp.length !== 6) {
      setErrors({ otp: 'Please enter a valid 6-digit OTP' })
      return
    }

    setLoading(true)
    try {
      await authAPI.verifyOTP({
        email: formData.email,
        otp: formData.otp,
      })

      toast.success('Email verified! Logging you in...')

      // Auto-login after verification
      const loginResponse = await authAPI.login({
        email: formData.email,
        password: formData.password,
      })

      const { access_token, refresh_token, user } = loginResponse.data
      setAuth(user, access_token, refresh_token)

      // Redirect based on role
      if (user.role === 'ADMIN') {
        navigate('/admin/users')
      } else {
        navigate('/dashboard')
      }
    } catch (error) {
      const message = error.response?.data?.error || 'OTP verification failed'
      toast.error(message)
      setErrors({ otp: message })
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (step === 3) {
      handleVerifyOTP()
    } else {
      handleNext()
    }
  }

  const strength = getPasswordStrength()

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
          <Link
            to="/"
            className="inline-flex items-center text-white hover:text-purple-400 mb-6 transition-colors"
          >
            <FiArrowLeft className="mr-2" />
            Back to home
          </Link>

          <div className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl shadow-2xl shadow-purple-500/20 p-8">
            <div className="text-center mb-8">
              <div className="flex items-center justify-center mx-auto mb-4">
                <Logo size="large" />
              </div>
              <h1 className="text-3xl font-bold text-white mb-2">
                Create Account
              </h1>
              <p className="text-gray-300">
                Join Key-Bridge for secure file transfers
              </p>
            </div>

            {/* Progress indicator */}
            <div className="flex items-center justify-center mb-8">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center font-semibold ${step >= 1 ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg shadow-purple-500/50' : 'bg-gray-800/60 border-2 border-purple-500/30 text-gray-400'
                }`}>
                1
              </div>
              <div className={`w-16 h-1 ${step >= 2 ? 'bg-gradient-to-r from-purple-500 to-pink-500' : 'bg-gray-800/60'
                }`} />
              <div className={`w-8 h-8 rounded-full flex items-center justify-center font-semibold ${step >= 2 ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg shadow-purple-500/50' : 'bg-gray-800/60 border-2 border-purple-500/30 text-gray-400'
                }`}>
                2
              </div>
              <div className={`w-16 h-1 ${step >= 3 ? 'bg-gradient-to-r from-purple-500 to-pink-500' : 'bg-gray-800/60'
                }`} />
              <div className={`w-8 h-8 rounded-full flex items-center justify-center font-semibold ${step >= 3 ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg shadow-purple-500/50' : 'bg-gray-800/60 border-2 border-purple-500/30 text-gray-400'
                }`}>
                3
              </div>
            </div>

            <form onSubmit={step === 1 ? (e) => { e.preventDefault(); handleNext(); } : handleSubmit}>
              {/* Step 1: Name, Email & User Type */}
              {step === 1 && (
                <motion.div
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="space-y-6"
                >
                  {/* User Type Selection */}
                  <div>
                    <label className="block text-sm font-medium text-white mb-3">
                      Register As
                    </label>
                    <div className="grid grid-cols-2 gap-3">
                      <button
                        type="button"
                        onClick={() => setUserType('user')}
                        className={`py-3 px-4 rounded-lg border-2 transition-all font-medium ${userType === 'user'
                            ? 'border-purple-500 bg-purple-500/20 text-white shadow-lg shadow-purple-500/30'
                            : 'border-purple-500/30 bg-gray-800/40 text-gray-300 hover:border-purple-500/50 hover:bg-purple-500/10'
                          }`}
                      >
                        User
                      </button>
                      <button
                        type="button"
                        onClick={() => setUserType('admin')}
                        className={`py-3 px-4 rounded-lg border-2 transition-all font-medium ${userType === 'admin'
                            ? 'border-pink-500 bg-pink-500/20 text-white shadow-lg shadow-pink-500/30'
                            : 'border-pink-500/30 bg-gray-800/40 text-gray-300 hover:border-pink-500/50 hover:bg-pink-500/10'
                          }`}
                      >
                        Admin
                      </button>
                    </div>
                  </div>

                  <div>
                    <label htmlFor="name" className="block text-sm font-medium text-white mb-2">
                      Full Name
                    </label>
                    <div className="relative">
                      <input
                        type="text"
                        id="name"
                        name="name"
                        value={formData.name}
                        onChange={handleChange}
                        className={`w-full px-4 py-3 bg-gray-800/60 border-2 rounded-lg text-white placeholder-gray-400 focus:outline-none transition-all ${errors.name
                            ? 'border-red-500 focus:border-red-400 focus:ring-2 focus:ring-red-500/50'
                            : 'border-purple-500/30 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50'
                          }`}
                        placeholder="John Doe"
                        autoComplete="name"
                        autoFocus
                      />
                    </div>
                    {errors.name && (
                      <motion.p
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mt-1 text-sm text-red-400"
                      >
                        {errors.name}
                      </motion.p>
                    )}
                  </div>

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
                        className={`w-full pl-12 pr-4 py-3 bg-gray-800/60 border-2 rounded-lg text-white placeholder-gray-400 focus:outline-none transition-all ${errors.email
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

                  <button type="submit" className="w-full py-3 px-4 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-purple-500/50 transition-all">
                    Continue
                  </button>
                </motion.div>
              )}

              {/* Step 2: Password */}
              {step === 2 && (
                <motion.div
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="space-y-6"
                >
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
                        className={`w-full pl-12 pr-12 py-3 bg-gray-800/60 border-2 rounded-lg text-white placeholder-gray-400 focus:outline-none transition-all ${errors.password
                            ? 'border-red-500 focus:border-red-400 focus:ring-2 focus:ring-red-500/50'
                            : 'border-purple-500/30 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50'
                          }`}
                        placeholder="Create a strong password"
                        autoComplete="new-password"
                        autoFocus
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

                    {/* Password strength meter */}
                    {formData.password && (
                      <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mt-3"
                      >
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm text-white">Password strength:</span>
                          <span className={`text-sm font-medium ${strength.score >= 4 ? 'text-pink-400' :
                              strength.score >= 3 ? 'text-purple-400' :
                                strength.score >= 2 ? 'text-purple-300' : 'text-red-400'
                            }`}>
                            {strength.label}
                          </span>
                        </div>
                        <div className="h-2 bg-gray-800/60 rounded-full overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${(strength.score / 5) * 100}%` }}
                            className="h-full bg-gradient-to-r from-purple-500 to-pink-500"
                          />
                        </div>
                      </motion.div>
                    )}

                    {/* Password requirements */}
                    <div className="mt-4 space-y-2">
                      {passwordRequirements.map((req, index) => {
                        const met = req.test(formData.password)
                        return (
                          <motion.div
                            key={index}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.1 }}
                            className="flex items-center text-sm"
                          >
                            <div className={`w-5 h-5 rounded-full flex items-center justify-center mr-2 ${met ? 'bg-gradient-to-r from-purple-500 to-pink-500' : 'bg-gray-700/60'
                              }`}>
                              {met ? <FiCheck className="text-white" size={12} /> : <FiX className="text-gray-400" size={12} />}
                            </div>
                            <span className={met ? 'text-white font-medium' : 'text-gray-400'}>
                              {req.label}
                            </span>
                          </motion.div>
                        )
                      })}
                    </div>
                  </div>

                  <div>
                    <label htmlFor="confirmPassword" className="block text-sm font-medium text-white mb-2">
                      Confirm Password
                    </label>
                    <div className="relative">
                      <FiLock className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
                      <input
                        type={showConfirmPassword ? 'text' : 'password'}
                        id="confirmPassword"
                        name="confirmPassword"
                        value={formData.confirmPassword}
                        onChange={handleChange}
                        className={`w-full pl-12 pr-12 py-3 bg-gray-800/60 border-2 rounded-lg text-white placeholder-gray-400 focus:outline-none transition-all ${errors.confirmPassword
                            ? 'border-red-500 focus:border-red-400 focus:ring-2 focus:ring-red-500/50'
                            : 'border-purple-500/30 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50'
                          }`}
                        placeholder="Confirm your password"
                        autoComplete="new-password"
                      />
                      <button
                        type="button"
                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                        className="absolute right-4 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-purple-400 transition-colors"
                      >
                        {showConfirmPassword ? <FiEyeOff /> : <FiEye />}
                      </button>
                    </div>
                    {errors.confirmPassword && (
                      <motion.p
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mt-1 text-sm text-red-400"
                      >
                        {errors.confirmPassword}
                      </motion.p>
                    )}
                  </div>

                  <div className="flex space-x-3">
                    <button
                      type="button"
                      onClick={() => setStep(1)}
                      className="flex-1 py-3 px-6 bg-transparent border-2 border-purple-500/50 text-white rounded-lg font-medium hover:bg-purple-500/20 hover:border-purple-400 transition-all shadow-md"
                    >
                      Back
                    </button>
                    <button
                      type="submit"
                      disabled={loading}
                      className="flex-1 py-3 px-6 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-medium hover:from-purple-600 hover:to-pink-600 transition-all shadow-lg shadow-purple-500/50 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
                    >
                      {loading ? (
                        <>
                          <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin mr-2" />
                          Creating...
                        </>
                      ) : (
                        `Create Account as ${userType === 'admin' ? 'Admin' : 'User'}`
                      )}
                    </button>
                  </div>
                </motion.div>
              )}

              {/* Step 3: OTP Verification */}
              {step === 3 && (
                <motion.div
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="space-y-6"
                >
                  <div className="text-center mb-6">
                    <div className="w-16 h-16 bg-gradient-to-r from-purple-500 to-pink-500 rounded-full flex items-center justify-center mx-auto mb-4">
                      <FiMail className="w-8 h-8 text-white" />
                    </div>
                    <h3 className="text-xl font-bold text-white mb-2">Verify Your Email</h3>
                    <p className="text-gray-400 text-sm">
                      We've sent a 6-digit code to<br />
                      <span className="text-purple-400 font-medium">{formData.email}</span>
                    </p>
                  </div>

                  <div>
                    <label htmlFor="otp" className="block text-sm font-medium text-white mb-2">
                      Enter OTP Code
                    </label>
                    <input
                      type="text"
                      id="otp"
                      name="otp"
                      value={formData.otp}
                      onChange={handleChange}
                      maxLength={6}
                      className={`w-full px-6 py-4 bg-gray-800/60 border-2 rounded-lg text-white text-center text-2xl font-mono tracking-widest placeholder-gray-400 focus:outline-none transition-all ${errors.otp
                          ? 'border-red-500 focus:border-red-400 focus:ring-2 focus:ring-red-500/50'
                          : 'border-purple-500/30 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50'
                        }`}
                      placeholder="000000"
                      autoComplete="off"
                      autoFocus
                    />
                    {errors.otp && (
                      <motion.p
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mt-2 text-sm text-red-400 text-center"
                      >
                        {errors.otp}
                      </motion.p>
                    )}
                  </div>

                  <div className="text-center">
                    <button
                      type="button"
                      onClick={handleResendOTP}
                      disabled={loading}
                      className="text-purple-400 hover:text-purple-300 text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      Didn't receive the code? Resend OTP
                    </button>
                  </div>

                  <button
                    type="submit"
                    disabled={loading || formData.otp.length !== 6}
                    className="w-full py-3 px-6 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-medium hover:from-purple-600 hover:to-pink-600 transition-all shadow-lg shadow-purple-500/50 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
                  >
                    {loading ? (
                      <>
                        <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin mr-2" />
                        Verifying...
                      </>
                    ) : (
                      'Verify & Complete Registration'
                    )}
                  </button>

                  <div className="text-center">
                    <button
                      type="button"
                      onClick={() => setStep(1)}
                      className="text-gray-400 hover:text-gray-300 text-sm font-medium transition-colors"
                    >
                      Start over
                    </button>
                  </div>
                </motion.div>
              )}
            </form>

            <div className="mt-6 text-center">
              <p className="text-white">
                Already have an account?{' '}
                <Link
                  to="/login"
                  className="text-purple-400 hover:text-purple-300 font-medium transition-colors"
                >
                  Sign in
                </Link>
              </p>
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

export default RegisterPage
