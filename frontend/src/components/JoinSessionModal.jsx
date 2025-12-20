import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FiX, FiKey, FiFileText } from 'react-icons/fi'
import toast from 'react-hot-toast'
import { sessionAPI } from '../services/api'

const JoinSessionModal = ({ isOpen, onClose, onSessionJoined }) => {
  const [formData, setFormData] = useState({
    sessionId: '',
    clientHalfKey: ''
  })
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)

    try {
      const response = await sessionAPI.joinSession({
        session_id: formData.sessionId,
        client_half_key: formData.clientHalfKey
      })

      toast.success('Session joined successfully!')
      onSessionJoined(response.data.session)
      setFormData({ sessionId: '', clientHalfKey: '' })
      onClose()
    } catch (error) {
      const errorMessage = error.response?.data?.error || 'Failed to join session'
      toast.error(errorMessage)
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
              className="bg-gray-900/90 backdrop-blur-xl border border-blue-500/30 rounded-2xl p-8 w-full max-w-md shadow-2xl shadow-blue-500/20"
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-white flex items-center gap-3">
                  <FiKey className="text-blue-400" />
                  Join Session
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
                Enter the session ID and client key you received via email to access the shared file.
              </p>

              {/* Form */}
              <form onSubmit={handleSubmit} className="space-y-6">
                <div>
                  <label className="block text-gray-300 mb-2 flex items-center gap-2">
                    <FiFileText className="text-blue-400" />
                    Session ID
                  </label>
                  <input
                    type="text"
                    name="sessionId"
                    value={formData.sessionId}
                    onChange={handleChange}
                    className="w-full px-4 py-3 bg-gray-800/50 border border-blue-500/30 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 transition-colors"
                    placeholder="e.g., 123e4567-e89b-12d3-a456-426614174000"
                    required
                  />
                </div>

                <div>
                  <label className="block text-gray-300 mb-2 flex items-center gap-2">
                    <FiKey className="text-blue-400" />
                    Client Half-Key
                  </label>
                  <input
                    type="text"
                    name="clientHalfKey"
                    value={formData.clientHalfKey}
                    onChange={handleChange}
                    className="w-full px-4 py-3 bg-gray-800/50 border border-blue-500/30 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 transition-colors font-mono text-sm"
                    placeholder="Paste the key from your email"
                    required
                  />
                </div>

                {/* Submit Button */}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full px-6 py-3 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-blue-500/50 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {loading ? 'Joining...' : 'Join Session'}
                </button>
              </form>

              {/* Help Text */}
              <div className="mt-6 p-4 bg-blue-500/10 border border-blue-500/20 rounded-lg">
                <p className="text-sm text-blue-300">
                  <strong>Note:</strong> The session ID and client key are sent to the receiver's email when a session is created.
                </p>
              </div>
            </motion.div>
          </div>
        </>
      )}
    </AnimatePresence>
  )
}

export default JoinSessionModal
