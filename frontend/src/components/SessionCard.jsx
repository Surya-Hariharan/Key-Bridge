import { useState } from 'react'
import { motion } from 'framer-motion'
import { FiClock, FiUser, FiMail, FiDownload, FiPause, FiPlay, FiChevronDown, FiChevronUp } from 'react-icons/fi'
import { sessionAPI } from '../services/api'
import toast from 'react-hot-toast'

const SessionCard = ({ session, onUpdate }) => {
  const [expanded, setExpanded] = useState(false)
  const [loading, setLoading] = useState(false)

  const getStatusColor = (status) => {
    switch (status) {
      case 'ACTIVE':
      case 'IN_PROGRESS':
        return 'bg-gradient-to-r from-green-500 to-emerald-500 text-white'
      case 'PENDING':
        return 'bg-gradient-to-r from-yellow-500 to-orange-500 text-white'
      case 'SUSPENDED':
        return 'bg-gradient-to-r from-blue-500 to-cyan-500 text-white'
      case 'COMPLETED':
        return 'bg-gradient-to-r from-purple-500 to-pink-500 text-white'
      case 'EXPIRED':
      case 'FAILED':
        return 'bg-gradient-to-r from-red-500 to-rose-500 text-white'
      default:
        return 'bg-gray-700 text-gray-300'
    }
  }

  const handleSuspend = async () => {
    if (!confirm('Are you sure you want to suspend this session?')) return

    setLoading(true)
    try {
      await sessionAPI.suspend(session.session_id)
      toast.success('Session suspended')
      onUpdate()
    } catch (error) {
      toast.error('Failed to suspend session')
    } finally {
      setLoading(false)
    }
  }

  const handleDownload = async () => {
    setLoading(true)
    try {
      const response = await sessionAPI.downloadFile(session.session_id)
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `session_${session.session_id}_file`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      toast.success('File downloaded')
    } catch (error) {
      toast.error('Failed to download file')
    } finally {
      setLoading(false)
    }
  }

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return (
    <motion.div
      layout
      className="bg-gray-800/40 backdrop-blur-xl border border-purple-500/20 rounded-xl p-4 hover:shadow-lg hover:shadow-purple-500/20 transition-all"
    >
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <div className="flex items-center space-x-3 mb-2">
            <h3 className="text-lg font-semibold text-white">
              Session: {session.session_id}
            </h3>
            <span className={`px-3 py-1 rounded-lg text-xs font-semibold shadow-lg ${getStatusColor(session.status)}`}>
              {session.status}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            <div className="flex items-center text-gray-300">
              <FiUser className="mr-2" />
              <span>Sender: {session.sender_email || 'N/A'}</span>
            </div>
            <div className="flex items-center text-gray-300">
              <FiMail className="mr-2" />
              <span>Receiver: {session.receiver_email || 'N/A'}</span>
            </div>
            <div className="flex items-center text-gray-300">
              <FiClock className="mr-2" />
              <span>Created: {formatDate(session.created_at)}</span>
            </div>
            {session.expires_at && (
              <div className="flex items-center text-gray-300">
                <FiClock className="mr-2" />
                <span>Expires: {formatDate(session.expires_at)}</span>
              </div>
            )}
          </div>
        </div>

        <div className="flex items-center space-x-2 ml-4">
          {session.status === 'ACTIVE' && (
            <>
              <button
                onClick={handleDownload}
                disabled={loading}
                className="p-2 bg-gray-800/50 border border-gray-700 rounded-lg text-purple-400 hover:bg-gray-700/50 hover:border-purple-500 transition-all disabled:opacity-50"
                title="Download file"
              >
                <FiDownload />
              </button>
              <button
                onClick={handleSuspend}
                disabled={loading}
                className="p-2 bg-gray-800/50 border border-gray-700 rounded-lg text-pink-400 hover:bg-gray-700/50 hover:border-pink-500 transition-all disabled:opacity-50"
                title="Suspend session"
              >
                <FiPause />
              </button>
            </>
          )}
          <button
            onClick={() => setExpanded(!expanded)}
            className="p-2 bg-gray-800/50 border border-gray-700 rounded-lg text-gray-300 hover:bg-gray-700/50 hover:border-purple-500 transition-all"
          >
            {expanded ? <FiChevronUp /> : <FiChevronDown />}
          </button>
        </div>
      </div>

      {/* Expanded details */}
      {expanded && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="mt-4 pt-4 border-t border-purple-500/30 space-y-3"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            <div>
              <span className="font-medium text-purple-400">Shared Secret:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.shared_secret || 'Not established'}
              </p>
            </div>
            <div>
              <span className="font-medium text-purple-400">OOB Token:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.oob_token || 'Not available'}
              </p>
            </div>
          </div>

          {session.sender_public_key && (
            <div>
              <span className="font-medium text-purple-400">Sender Public Key:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.sender_public_key}
              </p>
            </div>
          )}

          {session.receiver_public_key && (
            <div>
              <span className="font-medium text-purple-400">Receiver Public Key:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.receiver_public_key}
              </p>
            </div>
          )}
        </motion.div>
      )}
    </motion.div>
  )
}

export default SessionCard
