import { useState, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FiX, FiMail, FiUpload, FiFile, FiTrash2, FiClock, FiMessageSquare, FiLock, FiAlertTriangle, FiUnlock, FiShield, FiArrowLeft, FiChevronRight } from 'react-icons/fi'
import { sessionAPI, dhKeyExchangeAPI, authAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'

const CreateSessionModal = ({ onClose, onSuccess }) => {
  const { user } = useAuthStore()
  const [currentStep, setCurrentStep] = useState(1) // 1: Form, 2: Method Selection, 3: Server Warning
  const [formData, setFormData] = useState({
    sender_email: user?.email || '',
    receiver_email: '',
    message: '',
    expires_hours: 24,
  })
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(false)
  const [errors, setErrors] = useState({})
  const [dragActive, setDragActive] = useState(false)
  const [selectedApproach, setSelectedApproach] = useState(null)
  const [showAdminWarning, setShowAdminWarning] = useState(false)

  // Auto-fill sender email from logged-in user
  useEffect(() => {
    if (user?.email) {
      setFormData(prev => ({ ...prev, sender_email: user.email }))
    }
  }, [user])

  // Prevent body scroll when modal is open
  useEffect(() => {
    document.body.classList.add('modal-open')
    return () => {
      document.body.classList.remove('modal-open')
    }
  }, [])

  // ESC key to go back
  useEffect(() => {
    const handleEsc = (e) => {
      if (e.key === 'Escape') {
        handleGoBack()
      }
    }
    window.addEventListener('keydown', handleEsc)
    return () => window.removeEventListener('keydown', handleEsc)
  }, [currentStep])

  const handleGoBack = () => {
    if (currentStep === 3) {
      setCurrentStep(2)
    } else if (currentStep === 2) {
      setCurrentStep(1)
    } else {
      onClose()
    }
  }

  // Check if receiver email is admin
  const checkReceiverEmail = useCallback(async (email) => {
    if (!email || !/\S+@\S+\.\S+/.test(email)) return

    try {
      const response = await authAPI.checkIfAdmin(email)
      if (response.data.is_admin) {
        setShowAdminWarning(true)
        setErrors(prev => ({ ...prev, receiver_email: 'This email is registered as an admin' }))
      }
    } catch (error) {
      console.error('Failed to check admin status:', error)
    }
  }, [])

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({ ...prev, [name]: value }))
    if (errors[name]) {
      setErrors(prev => ({ ...prev, [name]: '' }))
    }

    // Check if receiver email is admin when it changes
    if (name === 'receiver_email' && value && /\S+@\S+\.\S+/.test(value)) {
      checkReceiverEmail(value)
    }
  }

  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true)
    } else if (e.type === "dragleave") {
      setDragActive(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFiles(e.dataTransfer.files)
    }
  }

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFiles(e.target.files)
    }
  }

  const handleFiles = (fileList) => {
    const newFiles = Array.from(fileList)
    
    // Check file count (max 5)
    if (files.length + newFiles.length > 5) {
      toast.error('Maximum 5 files allowed per session')
      return
    }
    
    // Check total size (max 50MB)
    const currentSize = files.reduce((sum, f) => sum + f.size, 0)
    const newSize = newFiles.reduce((sum, f) => sum + f.size, 0)
    const totalSize = currentSize + newSize
    const maxSize = 50 * 1024 * 1024 // 50MB
    
    if (totalSize > maxSize) {
      toast.error(`Total file size exceeds 50MB limit. Current: ${(totalSize / 1024 / 1024).toFixed(2)}MB`)
      return
    }
    
    setFiles(prev => [...prev, ...newFiles])
  }

  const removeFile = (index) => {
    setFiles(prev => prev.filter((_, i) => i !== index))
  }

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  const getTotalSize = () => {
    return files.reduce((sum, f) => sum + f.size, 0)
  }

  const validate = () => {
    const newErrors = {}
    
    if (!formData.sender_email) {
      newErrors.sender_email = 'Your email is required'
    } else if (!/\S+@\S+\.\S+/.test(formData.sender_email)) {
      newErrors.sender_email = 'Email is invalid'
    }
    
    if (!formData.receiver_email) {
      newErrors.receiver_email = 'Receiver email is required'
    } else if (!/\S+@\S+\.\S+/.test(formData.receiver_email)) {
      newErrors.receiver_email = 'Email is invalid'
    }
    
    if (formData.sender_email === formData.receiver_email) {
      newErrors.receiver_email = 'Cannot send files to yourself'
    }
    
    if (files.length === 0) {
      newErrors.files = 'At least one file is required'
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

    // Check if receiver email is an admin before proceeding
    try {
      const response = await authAPI.checkIfAdmin(formData.receiver_email)
      if (response.data.is_admin) {
        setShowAdminWarning(true)
        setErrors(prev => ({ ...prev, receiver_email: 'This email is registered as an admin' }))
        return
      }
    } catch (error) {
      console.error('Failed to check admin status:', error)
      toast.error('Failed to validate receiver email. Please try again.')
      return
    }

    // Move to step 2: Method selection
    setCurrentStep(2)
  }

  const handleApproachSelected = (approach) => {
    setSelectedApproach(approach)
    
    if (approach === 'server') {
      // Show warning for server approach (step 3)
      setCurrentStep(3)
    } else {
      // Proceed directly with OOB approach
      createSessionWithApproach('oob')
    }
  }

  const handleServerWarningConfirm = () => {
    createSessionWithApproach('server')
  }

  const createSessionWithApproach = async (approach) => {
    setLoading(true)
    try {
      // Create FormData for file upload
      const formDataToSend = new FormData()
      formDataToSend.append('sender_email', formData.sender_email)
      formDataToSend.append('receiver_email', formData.receiver_email)
      formDataToSend.append('message', formData.message)
      formDataToSend.append('expires_hours', formData.expires_hours)
      formDataToSend.append('approach', approach)
      
      // Append all files
      console.log(`📤 Creating session with ${files.length} file(s):`)
      files.forEach((file, index) => {
        console.log(`   File ${index + 1}:`, file.name, `(${file.size} bytes)`, file.type)
        formDataToSend.append('files', file)
      })
      
      // Debug: Log FormData contents
      console.log('📋 FormData contents:')
      for (let [key, value] of formDataToSend.entries()) {
        if (value instanceof File) {
          console.log(`   ${key}:`, value.name, `(${value.size} bytes)`)
        } else {
          console.log(`   ${key}:`, value)
        }
      }
      
      console.log('📨 Sending session creation request with approach:', approach)
      const response = await sessionAPI.create(formDataToSend)
      const session = response.data.session
      const emailSent = response.data.email_sent
      
      console.log('✅ Session created:', session.session_id)
      console.log('   Files in response:', session.file_count)
      console.log('   Session data:', session)
      
      // Show appropriate success message based on approach
      if (approach === 'oob') {
        if (emailSent) {
          toast.success(`✅ Session created with SECURE approach! Encryption key sent to ${formData.receiver_email} via email.`, {
            duration: 5000,
          })
        } else {
          toast.error('⚠️ Session created but email sending failed. Please notify the receiver manually.', {
            duration: 5000,
          })
        }
      } else {
        toast.success('🔓 Session created with SERVER approach. Warning: This is intentionally insecure for MITM demonstration!', {
          duration: 5000,
          icon: '⚠️',
        })
      }
      
      // Close modal and notify parent
      onSuccess({
        ...session,
        approach: approach,
        email_sent: emailSent
      })
    } catch (error) {
      const message = error.response?.data?.error || 'Failed to create session'
      console.error('❌ Session creation failed:', error)
      console.error('   Error details:', error.response?.data)
      toast.error(message)
      setErrors({ submit: message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <AnimatePresence>
      <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4 overflow-y-auto">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.95 }}
          className="bg-gray-900/90 backdrop-blur-xl border border-purple-500/30 rounded-2xl shadow-2xl w-full max-w-2xl my-8"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header */}
          <div className="flex items-center justify-between p-6 border-b border-purple-500/20">
            <div>
              <h2 className="text-2xl font-bold text-white">
                Create Secure Session
              </h2>
              <p className="text-sm text-gray-400 mt-1">Send up to 5 files (max 50MB total)</p>
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-purple-400 hover:bg-purple-500/10 rounded-lg p-1 transition-colors"
            >
              <FiX size={24} />
            </button>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="p-6 space-y-6 max-h-[70vh] overflow-y-auto">
            {/* Sender Email */}
            <div>
              <label htmlFor="sender_email" className="block text-sm font-medium text-gray-300 mb-2 flex items-center gap-2">
                Your Email Address *
                <FiLock size={14} className="text-purple-400" title="Auto-filled from your account" />
              </label>
              <div className="relative">
                <FiMail className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
                <input
                  type="email"
                  id="sender_email"
                  name="sender_email"
                  value={formData.sender_email}
                  readOnly
                  disabled
                  className="w-full pl-12 pr-4 py-3 bg-gray-800/30 border border-purple-500/20 rounded-lg text-gray-400 cursor-not-allowed opacity-75"
                  placeholder="your.email@example.com"
                />
              </div>
              <p className="mt-1 text-xs text-gray-500">Auto-filled from your logged-in account</p>
            </div>

            {/* Receiver Email */}
            <div>
              <label htmlFor="receiver_email" className="block text-sm font-medium text-gray-300 mb-2">
                Receiver's Email Address *
              </label>
              <div className="relative">
                <FiMail className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
                <input
                  type="email"
                  id="receiver_email"
                  name="receiver_email"
                  value={formData.receiver_email}
                  onChange={handleChange}
                  className={`w-full pl-12 pr-4 py-3 bg-gray-800/50 border ${errors.receiver_email ? 'border-red-500' : 'border-purple-500/30'} rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500/50 transition-all`}
                  placeholder="receiver@example.com"
                />
              </div>
              {errors.receiver_email && (
                <motion.p initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mt-1 text-sm text-red-400">
                  {errors.receiver_email}
                </motion.p>
              )}
            </div>

            {/* File Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Files * (Max 5 files, 50MB total)
              </label>
              <div
                className={`border-2 border-dashed rounded-lg p-6 text-center transition-all ${
                  dragActive 
                    ? 'border-purple-500 bg-purple-500/10' 
                    : errors.files 
                    ? 'border-red-500' 
                    : 'border-purple-500/30 hover:border-purple-500/50'
                }`}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
              >
                <FiUpload className="mx-auto text-4xl text-purple-400 mb-3" />
                <p className="text-gray-300 mb-2">Drag and drop files here, or click to browse</p>
                <input
                  type="file"
                  multiple
                  onChange={handleFileInput}
                  className="hidden"
                  id="file-upload"
                />
                <label
                  htmlFor="file-upload"
                  className="inline-block px-4 py-2 bg-purple-500/20 border border-purple-500/30 text-purple-300 rounded-lg cursor-pointer hover:bg-purple-500/30 transition-colors"
                >
                  Browse Files
                </label>
              </div>
              {errors.files && (
                <motion.p initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mt-1 text-sm text-red-400">
                  {errors.files}
                </motion.p>
              )}
            </div>

            {/* File List */}
            {files.length > 0 && (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm text-gray-300">
                  <span className="font-medium">Files ({files.length}/5)</span>
                  <span>Total: {formatFileSize(getTotalSize())} / 50 MB</span>
                </div>
                {files.map((file, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                    className="flex items-center justify-between bg-gray-800/50 border border-purple-500/20 rounded-lg p-3"
                  >
                    <div className="flex items-center space-x-3 flex-1 min-w-0">
                      <FiFile className="text-purple-400 flex-shrink-0" />
                      <div className="min-w-0 flex-1">
                        <p className="text-white text-sm truncate">{file.name}</p>
                        <p className="text-gray-400 text-xs">{formatFileSize(file.size)}</p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeFile(index)}
                      className="text-red-400 hover:text-red-300 hover:bg-red-500/10 rounded p-1 transition-colors ml-2"
                    >
                      <FiTrash2 size={18} />
                    </button>
                  </motion.div>
                ))}
              </div>
            )}

            {/* Message */}
            <div>
              <label htmlFor="message" className="block text-sm font-medium text-gray-300 mb-2">
                Message (Optional)
              </label>
              <div className="relative">
                <FiMessageSquare className="absolute left-4 top-4 text-gray-400" />
                <textarea
                  id="message"
                  name="message"
                  value={formData.message}
                  onChange={handleChange}
                  rows={3}
                  className="w-full pl-12 pr-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500/50 transition-all resize-none"
                  placeholder="Add a message for the receiver..."
                />
              </div>
            </div>

            {/* Expiry Time */}
            <div>
              <label htmlFor="expires_hours" className="block text-sm font-medium text-gray-300 mb-2">
                Session Expiry Time
              </label>
              <div className="relative">
                <FiClock className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
                <select
                  id="expires_hours"
                  name="expires_hours"
                  value={formData.expires_hours}
                  onChange={handleChange}
                  className="w-full pl-12 pr-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-purple-500/50 transition-all appearance-none cursor-pointer [&>option]:bg-gray-900 [&>option]:text-white [&>option]:py-2 [&>option]:px-4"
                  style={{
                    backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 24 24' stroke='%23a78bfa'%3E%3Cpath stroke-linecap='round' stroke-linejoin='round' stroke-width='2' d='M19 9l-7 7-7-7'%3E%3C/path%3E%3C/svg%3E")`,
                    backgroundRepeat: 'no-repeat',
                    backgroundPosition: 'right 1rem center',
                    backgroundSize: '1.5rem'
                  }}
                >
                  <option value={1} className="bg-gray-900 text-white hover:bg-purple-500/20">1 hour</option>
                  <option value={6} className="bg-gray-900 text-white hover:bg-purple-500/20">6 hours</option>
                  <option value={12} className="bg-gray-900 text-white hover:bg-purple-500/20">12 hours</option>
                  <option value={24} className="bg-gray-900 text-white hover:bg-purple-500/20">24 hours (Default)</option>
                  <option value={48} className="bg-gray-900 text-white hover:bg-purple-500/20">48 hours</option>
                  <option value={72} className="bg-gray-900 text-white hover:bg-purple-500/20">72 hours</option>
                </select>
              </div>
            </div>

            {errors.submit && (
              <motion.div
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className="p-4 bg-red-500/10 border border-red-500/30 rounded-lg"
              >
                <p className="text-sm text-red-400">{errors.submit}</p>
              </motion.div>
            )}

            <div className="bg-purple-500/10 border border-purple-500/30 rounded-lg p-4">
              <p className="text-sm text-purple-200">
                <strong>🔐 Next Step:</strong> After filling out this form, you'll choose between two key exchange approaches:
              </p>
              <ul className="mt-2 space-y-1 text-xs text-purple-300 ml-4 list-disc">
                <li><strong>OOB Approach (Recommended):</strong> Encryption key sent via email (secure)</li>
                <li><strong>Server Approach:</strong> Key sent directly via server (insecure, for demonstration)</li>
              </ul>
            </div>

            {/* Actions */}
            <div className="flex space-x-3 pt-4">
              <button
                type="button"
                onClick={onClose}
                className="flex-1 px-4 py-3 bg-gray-800/50 border border-purple-500/30 text-gray-300 rounded-lg font-semibold hover:bg-gray-700/50 transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="flex-1 px-4 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/50 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
              >
                {loading ? (
                  <>
                    <div className="animate-spin rounded-full h-5 w-5 border-t-2 border-b-2 border-white mr-2" />
                    Creating...
                  </>
                ) : (
                  'Create Session'
                )}
              </button>
            </div>
          </form>
        </motion.div>
      </div>
      
      {/* Approach Selection Modal */}
      {showApproachModal && (
        <KeyExchangeMethodModal
          onClose={() => setShowApproachModal(false)}
          onSelectMethod={(sendViaEmail) => handleApproachSelected(sendViaEmail ? 'oob' : 'server')}
          receiverEmail={formData.receiver_email}
        />
      )}

      {/* Server Approach Warning Modal */}
      {showServerWarning && (
        <div className="fixed inset-0 bg-gray-900/80 z-[100] flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
            className="bg-gray-800/95 border border-red-500/40 rounded-xl shadow-2xl w-full max-w-lg max-h-[80vh] flex flex-col"
          >
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b border-red-500/30 bg-red-500/10">
              <div className="flex items-center gap-3">
                <FiAlertTriangle className="text-red-400 text-2xl" />
                <div>
                  <h2 className="text-lg font-bold text-white">
                    Security Warning
                  </h2>
                  <p className="text-sm text-red-300">Server Approach Selected</p>
                </div>
              </div>
            </div>

            {/* Content */}
            <div className="p-4 space-y-3 overflow-y-auto flex-1">
              <div className="bg-red-500/20 border border-red-500/40 rounded-lg p-3">
                <h3 className="text-base font-bold text-red-300 mb-2 flex items-center gap-2">
                  <FiUnlock />
                  You are about to create an INSECURE session
                </h3>
                <p className="text-sm text-gray-200">
                  By choosing the <strong>Server Approach</strong>, the encryption key will be sent directly through the application server, making it vulnerable to Man-in-the-Middle (MITM) attacks.
                </p>
              </div>

              <div className="space-y-2">
                <h4 className="text-sm font-bold text-white">This means:</h4>
                <div className="space-y-1.5">
                  <div className="flex items-start gap-2 text-sm text-gray-300">
                    <span className="text-red-400 mt-1">⚠</span>
                    <span>An attacker could intercept and replace the encryption key</span>
                  </div>
                  <div className="flex items-start gap-2 text-sm text-gray-300">
                    <span className="text-red-400 mt-1">⚠</span>
                    <span>Your files could be decrypted by unauthorized parties</span>
                  </div>
                  <div className="flex items-start gap-2 text-sm text-gray-300">
                    <span className="text-red-400 mt-1">⚠</span>
                    <span>There is no way to verify the receiver's identity</span>
                  </div>
                </div>
              </div>

              <div className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-3">
                <p className="text-sm text-orange-200">
                  <strong>📚 Educational Purpose:</strong> This option is designed for demonstrating security vulnerabilities. Use the <strong>Out-of-Band (Email)</strong> approach for real secure file transfers.
                </p>
              </div>

              <div className="pt-2">
                <p className="text-sm font-bold text-white mb-1">Are you sure you want to continue?</p>
                <p className="text-xs text-gray-400">
                  Only proceed if you understand the risks and are using this for demonstration purposes.
                </p>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-2 p-4 border-t border-red-500/20 flex-shrink-0">
              <button
                onClick={() => {
                  setShowServerWarning(false)
                  setShowApproachModal(true) // Go back to selection
                }}
                className="flex-1 px-4 py-2 bg-gray-700/50 border border-gray-600 text-gray-300 rounded-lg text-sm font-semibold hover:bg-gray-600/50 transition-colors"
              >
                Go Back
              </button>
              <button
                onClick={handleServerWarningConfirm}
                className="flex-1 px-4 py-2 bg-gradient-to-r from-red-600 to-orange-600 text-white rounded-lg text-sm font-semibold hover:shadow-lg hover:shadow-red-500/50 transition-all flex items-center justify-center gap-2"
              >
                <FiAlertTriangle size={16} />
                I Understand, Proceed
              </button>
            </div>
          </motion.div>
        </div>
      )}

      {/* Admin Email Warning Modal */}
      {showAdminWarning && (
        <div className="fixed inset-0 bg-gray-900/80 z-[100] flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
            className="bg-gray-800/95 border border-red-500/40 rounded-xl shadow-2xl w-full max-w-md"
          >
            {/* Header */}
            <div className="flex items-center gap-3 p-4 border-b border-red-500/30 bg-red-500/10">
              <FiShield className="text-red-400 text-xl" />
              <div>
                <h2 className="text-base font-bold text-white">Cannot Send to Admin</h2>
                <p className="text-xs text-red-300">Restricted Recipient</p>
              </div>
            </div>

            {/* Content */}
            <div className="p-4 space-y-3">
              <div className="bg-red-500/20 border border-red-500/40 rounded-lg p-3">
                <p className="text-sm text-gray-200">
                  The email address you entered is registered as an <strong>administrator</strong> in the system.
                </p>
              </div>

              <div className="space-y-2">
                <p className="text-xs text-gray-300">
                  For security reasons, you cannot create file transfer sessions to admin accounts. Admin accounts are reserved for system management only.
                </p>
                <p className="text-xs text-gray-400">
                  Please use a different email address for the recipient.
                </p>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-2 p-4 border-t border-red-500/20">
              <button
                onClick={() => {
                  setShowAdminWarning(false)
                  setFormData(prev => ({ ...prev, receiver_email: '' }))
                }}
                className="flex-1 px-4 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg text-sm font-semibold hover:shadow-lg hover:shadow-purple-500/50 transition-all"
              >
                Understood
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  )
}

export default CreateSessionModal
