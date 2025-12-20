import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { FiPlus, FiSearch, FiFilter } from 'react-icons/fi'
import { sessionAPI } from '../services/api'
import toast from 'react-hot-toast'
import CreateSessionModal from '../components/CreateSessionModal'
import SessionCard from '../components/SessionCard'

const SessionsPage = () => {
  const [sessions, setSessions] = useState([])
  const [filteredSessions, setFilteredSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')

  useEffect(() => {
    fetchSessions()
  }, [])

  useEffect(() => {
    filterSessions()
  }, [sessions, searchTerm, statusFilter])

  const fetchSessions = async () => {
    try {
      const response = await sessionAPI.getAll()
      setSessions(response.data.sessions || [])
    } catch (error) {
      toast.error('Failed to load sessions')
    } finally {
      setLoading(false)
    }
  }

  const filterSessions = () => {
    let filtered = [...sessions]

    // Apply status filter
    if (statusFilter !== 'ALL') {
      filtered = filtered.filter(s => s.status === statusFilter)
    }

    // Apply search filter
    if (searchTerm) {
      filtered = filtered.filter(s => 
        s.session_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
        s.receiver_email?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        s.sender_email?.toLowerCase().includes(searchTerm.toLowerCase())
      )
    }

    setFilteredSessions(filtered)
  }

  const handleSessionCreated = () => {
    setShowCreateModal(false)
    fetchSessions()
    toast.success('Session created successfully!')
  }

  const statusOptions = [
    { value: 'ALL', label: 'All Sessions', count: sessions.length },
    { value: 'PENDING', label: 'Pending', count: sessions.filter(s => s.status === 'PENDING').length },
    { value: 'ACTIVE', label: 'Active', count: sessions.filter(s => s.status === 'ACTIVE').length },
    { value: 'SUSPENDED', label: 'Suspended', count: sessions.filter(s => s.status === 'SUSPENDED').length },
    { value: 'COMPLETED', label: 'Completed', count: sessions.filter(s => s.status === 'COMPLETED').length },
    { value: 'EXPIRED', label: 'Expired', count: sessions.filter(s => s.status === 'EXPIRED').length },
  ]

  return (
    <div className="space-y-6 pt-20">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Sessions
          </h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            Manage your secure file transfer sessions
          </p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="btn btn-primary flex items-center justify-center"
        >
          <FiPlus className="mr-2" />
          New Session
        </button>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="flex flex-col sm:flex-row gap-4">
          {/* Search */}
          <div className="flex-1">
            <div className="relative">
              <FiSearch className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search by session ID or email..."
                className="input pl-12 w-full"
              />
            </div>
          </div>

          {/* Status filter */}
          <div className="sm:w-48">
            <div className="relative">
              <FiFilter className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" />
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="input pl-12 w-full"
              >
                {statusOptions.map(option => (
                  <option key={option.value} value={option.value}>
                    {option.label} ({option.count})
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Status badges */}
      <div className="flex flex-wrap gap-2">
        {statusOptions.map((option) => (
          <button
            key={option.value}
            onClick={() => setStatusFilter(option.value)}
            className={`px-4 py-2 rounded-lg font-medium transition-all ${
              statusFilter === option.value
                ? 'bg-primary-500 text-white shadow-lg'
                : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'
            }`}
          >
            {option.label} <span className="ml-1">({option.count})</span>
          </button>
        ))}
      </div>

      {/* Sessions list */}
      <div className="space-y-4">
        {loading ? (
          <div className="flex justify-center py-12">
            <div className="spinner" />
          </div>
        ) : filteredSessions.length === 0 ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="card text-center py-12"
          >
            <p className="text-gray-600 dark:text-gray-400">
              {searchTerm || statusFilter !== 'ALL' 
                ? 'No sessions match your filters'
                : 'No sessions yet. Create your first one!'}
            </p>
          </motion.div>
        ) : (
          filteredSessions.map((session, index) => (
            <motion.div
              key={session.session_id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
            >
              <SessionCard session={session} onUpdate={fetchSessions} />
            </motion.div>
          ))
        )}
      </div>

      {/* Create session modal */}
      {showCreateModal && (
        <CreateSessionModal
          onClose={() => setShowCreateModal(false)}
          onSuccess={handleSessionCreated}
        />
      )}
    </div>
  )
}

export default SessionsPage
