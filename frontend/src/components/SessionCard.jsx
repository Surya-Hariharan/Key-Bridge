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
        return 'badge-success'
      case 'PENDING':
        return 'badge-warning'
      case 'SUSPENDED':
        return 'badge-info'
      case 'COMPLETED':
        return 'badge-primary'
      case 'EXPIRED':
        return 'badge-danger'
      default:
        return 'badge-secondary'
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
      className="card hover:shadow-lg transition-shadow"
    >
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <div className="flex items-center space-x-3 mb-2">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Session: {session.session_id}
            </h3>
            <span className={`badge ${getStatusColor(session.status)}`}>
              {session.status}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            <div className="flex items-center text-gray-600 dark:text-gray-400">
              <FiUser className="mr-2" />
              <span>Sender: {session.sender_email || 'N/A'}</span>
            </div>
            <div className="flex items-center text-gray-600 dark:text-gray-400">
              <FiMail className="mr-2" />
              <span>Receiver: {session.receiver_email || 'N/A'}</span>
            </div>
            <div className="flex items-center text-gray-600 dark:text-gray-400">
              <FiClock className="mr-2" />
              <span>Created: {formatDate(session.created_at)}</span>
            </div>
            {session.expires_at && (
              <div className="flex items-center text-gray-600 dark:text-gray-400">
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
                className="btn btn-secondary btn-sm"
                title="Download file"
              >
                <FiDownload />
              </button>
              <button
                onClick={handleSuspend}
                disabled={loading}
                className="btn btn-secondary btn-sm"
                title="Suspend session"
              >
                <FiPause />
              </button>
            </>
          )}
          <button
            onClick={() => setExpanded(!expanded)}
            className="btn btn-secondary btn-sm"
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
          className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700 space-y-3"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            <div>
              <span className="font-medium text-gray-700 dark:text-gray-300">Shared Secret:</span>
              <p className="text-gray-600 dark:text-gray-400 font-mono text-xs mt-1 break-all">
                {session.shared_secret || 'Not established'}
              </p>
            </div>
            <div>
              <span className="font-medium text-gray-700 dark:text-gray-300">OOB Token:</span>
              <p className="text-gray-600 dark:text-gray-400 font-mono text-xs mt-1 break-all">
                {session.oob_token || 'Not available'}
              </p>
            </div>
          </div>

          {session.sender_public_key && (
            <div>
              <span className="font-medium text-gray-700 dark:text-gray-300">Sender Public Key:</span>
              <p className="text-gray-600 dark:text-gray-400 font-mono text-xs mt-1 break-all">
                {session.sender_public_key}
              </p>
            </div>
          )}

          {session.receiver_public_key && (
            <div>
              <span className="font-medium text-gray-700 dark:text-gray-300">Receiver Public Key:</span>
              <p className="text-gray-600 dark:text-gray-400 font-mono text-xs mt-1 break-all">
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
