import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FiX, FiKey, FiFileText, FiClock } from 'react-icons/fi'
import toast from 'react-hot-toast'
import { transferAPI } from '../../../api/transfers.js'

const JoinTransferDialog = ({ isOpen, onClose, onSessionJoined }) => {
  const [formData, setFormData] = useState({
    sessionId: '',
    keyShare: ''  // Changed from clientHalfKey to keyShare
  })
  const [loading, setLoading] = useState(false)

  // Prevent body scroll when modal is open
  useEffect(() => {
    if (isOpen) {
      document.body.classList.add('modal-open')
    } else {
      document.body.classList.remove('modal-open')
    }
    return () => {
      document.body.classList.remove('modal-open')
    }
  }, [isOpen])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)

    try {
      const response = await transferAPI.joinSession({
        session_id: formData.sessionId,
        key_share: formData.keyShare  // Updated field name
      })

      toast.success('Session joined successfully! ✅')
      onSessionJoined(response.data.session)
      setFormData({ sessionId: '', keyShare: '' })
      onClose()
    } catch (error) {
      const errorMessage = error.response?.data?.error || 'Failed to join session'
      if (errorMessage.includes('expired')) {
        toast.error('⏰ Session has expired!')
      } else if (errorMessage.includes('invalid')) {
        toast.error('❌ Invalid Session ID or Access Key')
      } else {
        toast.error(errorMessage)
      }
    } finally {
      setLoading(false)
    }
  }

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    })
  }

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
          />

          {/* Modal */}
          <div className="fixed inset-0 flex items-center justify-center z-50 p-4">
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 20 }}
              className="bg-gray-900/90 backdrop-blur-xl border border-purple-500/30 rounded-2xl p-8 w-full max-w-md shadow-2xl shadow-purple-500/20"
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-white flex items-center gap-3">
                  <FiKey className="text-purple-400" />
                  Join Secure Session
                </h2>
                <button
                  onClick={onClose}
                  className="text-gray-400 hover:text-white transition-colors"
                >
                  <FiX size={24} />
                </button>
              </div>

              {/* Info Text */}
              <p className="text-gray-300 mb-6">
                Enter the <strong>Session ID</strong> and <strong>Access Key</strong> you received via email to securely access the shared files.
              </p>

              {/* Form */}
              <form onSubmit={handleSubmit} className="space-y-6">
                <div>
                  <label className="block text-gray-300 mb-2 flex items-center gap-2">
                    <FiFileText className="text-purple-400" />
                    Session ID *
                  </label>
                  <input
                    type="text"
                    name="sessionId"
                    value={formData.sessionId}
                    onChange={handleChange}
                    className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50 transition-all"
                    placeholder="e.g., 123e4567-e89b-12d3-a456-426614174000"
                    required
                  />
                </div>

                <div>
                  <label className="block text-gray-300 mb-2 flex items-center gap-2">
                    <FiKey className="text-purple-400" />
                    Access Key (Second Half) *
                  </label>
                  <input
                    type="text"
                    name="keyShare"
                    value={formData.keyShare}
                    onChange={handleChange}
                    className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50 transition-all font-mono text-sm"
                    placeholder="Paste the access key from your email"
                    required
                  />
                  <p className="mt-1 text-xs text-gray-400">
                    🔐 This is the secure key share sent to your email
                  </p>
                </div>

                {/* Submit Button */}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/50 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
                >
                  {loading ? (
                    <>
                      <div className="animate-spin rounded-full h-5 w-5 border-t-2 border-b-2 border-white mr-2" />
                      Validating...
                    </>
                  ) : (
                    <>
                      <FiKey className="mr-2" />
                      Join Session
                    </>
                  )}
                </button>
              </form>

              {/* Help Text */}
              <div className="mt-6 p-4 bg-purple-500/10 border border-purple-500/20 rounded-lg">
                <div className="flex items-start gap-2">
                  <FiClock className="text-purple-400 mt-0.5 flex-shrink-0" />
                  <div className="text-sm text-purple-200">
                    <strong>⏰ Time-Limited Access:</strong> Sessions expire after the time limit set by the sender. Make sure to join before the countdown reaches zero!
                  </div>
                </div>
              </div>

              <div className="mt-4 p-4 bg-gray-800/50 border border-gray-700 rounded-lg">
                <p className="text-xs text-gray-400">
                  <strong>Security Notice:</strong> Both the Session ID and Access Key are required. They were sent to your email when the sender created this secure transfer. Never share these credentials.
                </p>
              </div>
            </motion.div>
          </div>
        </>
      )}
    </AnimatePresence>
  )
}

export default JoinTransferDialog
