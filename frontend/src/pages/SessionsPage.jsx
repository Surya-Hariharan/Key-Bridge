import { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FiPlus, FiSearch, FiFilter, FiTrash2, FiX } from 'react-icons/fi'
import { sessionAPI } from '../services/api'
import toast from 'react-hot-toast'
import CreateSessionModal from '../components/CreateSessionModal'
import SessionCard from '../components/SessionCard'
import { useAuthStore } from '../store/authStore'

const SessionsPage = () => {
  const [sessions, setSessions] = useState([])
  const [filteredSessions, setFilteredSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [selectedSessions, setSelectedSessions] = useState(new Set())
  const [selectionMode, setSelectionMode] = useState(false)
  const [bulkDeleting, setBulkDeleting] = useState(false)
  const { user } = useAuthStore()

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

  const toggleSessionSelection = (sessionId) => {
    setSelectedSessions(prev => {
      const newSet = new Set(prev)
      if (newSet.has(sessionId)) {
        newSet.delete(sessionId)
      } else {
        newSet.add(sessionId)
      }
      return newSet
    })
  }

  const selectAll = () => {
    // Only select sessions that the user owns (is sender)
    const ownedSessions = filteredSessions.filter(s => s.sender_id === user?.user_id)
    setSelectedSessions(new Set(ownedSessions.map(s => s.session_id)))
  }

  const deselectAll = () => {
    setSelectedSessions(new Set())
  }

  const handleBulkDelete = async () => {
    if (selectedSessions.size === 0) return

    const confirmed = window.confirm(
      `Are you sure you want to delete ${selectedSessions.size} session(s)? This action cannot be undone.`
    )
    
    if (!confirmed) return

    setBulkDeleting(true)
    try {
      const sessionIds = Array.from(selectedSessions)
      const response = await sessionAPI.bulkDeleteSessions(sessionIds)
      
      const { summary, results } = response.data
      
      if (summary.failed === 0) {
        toast.success(`Successfully deleted ${summary.successful} session(s)`)
      } else {
        toast.success(`Deleted ${summary.successful} session(s), ${summary.failed} failed`)
        // Show failed sessions
        const failedResults = results.filter(r => !r.success)
        console.error('Failed deletions:', failedResults)
      }
      
      // Refresh sessions
      await fetchSessions()
      setSelectedSessions(new Set())
      setSelectionMode(false)
    } catch (error) {
      toast.error(error.response?.data?.error || 'Failed to delete sessions')
    } finally {
      setBulkDeleting(false)
    }
  }

  const getUserOwnedCount = () => {
    return filteredSessions.filter(s => s.sender_id === user?.user_id).length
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
    <div className="space-y-6 pb-8 pt-20">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white">
            Sessions
          </h1>
          <p className="text-gray-300 mt-1">
            Manage your secure file transfer sessions
          </p>
        </div>
        <div className="flex gap-3">
          {getUserOwnedCount() > 0 && (
            <button
              onClick={() => {
                setSelectionMode(!selectionMode)
                setSelectedSessions(new Set())
              }}
              className={`px-6 py-3 rounded-lg font-semibold transition-all flex items-center ${
                selectionMode
                  ? 'bg-gray-700 text-white hover:bg-gray-600'
                  : 'bg-gray-800 border border-purple-500/50 text-white hover:bg-gray-700'
              }`}
            >
              {selectionMode ? (
                <>
                  <FiX className="mr-2" />
                  Cancel
                </>
              ) : (
                'Select Sessions'
              )}
            </button>
          )}
          <button
            onClick={() => setShowCreateModal(true)}
            className="px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/50 transition-all flex items-center"
          >
            <FiPlus className="mr-2" />
            New Session
          </button>
        </div>
      </div>

      {/* Bulk action bar */}
      <AnimatePresence>
        {selectionMode && selectedSessions.size > 0 && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="bg-gradient-to-r from-purple-600/90 to-pink-600/90 backdrop-blur-xl border border-purple-400/50 rounded-xl p-4 shadow-lg shadow-purple-500/20"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <span className="text-white font-semibold">
                  {selectedSessions.size} session(s) selected
                </span>
                <div className="flex gap-2">
                  <button
                    onClick={selectAll}
                    className="px-3 py-1 bg-white/20 hover:bg-white/30 text-white rounded-lg text-sm transition-colors"
                  >
                    Select All ({getUserOwnedCount()})
                  </button>
                  <button
                    onClick={deselectAll}
                    className="px-3 py-1 bg-white/20 hover:bg-white/30 text-white rounded-lg text-sm transition-colors"
                  >
                    Deselect All
                  </button>
                </div>
              </div>
              <button
                onClick={handleBulkDelete}
                disabled={bulkDeleting}
                className="px-6 py-2 bg-red-500 hover:bg-red-600 disabled:bg-red-500/50 text-white rounded-lg font-semibold transition-all flex items-center shadow-lg shadow-red-500/30"
              >
                <FiTrash2 className="mr-2" />
                {bulkDeleting ? 'Deleting...' : `Delete ${selectedSessions.size}`}
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Filters */}
      <div className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-xl p-6">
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
                className="w-full pl-12 pr-4 py-3 bg-gray-800/50 border border-gray-700 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:border-purple-500 transition-colors"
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
                className="w-full pl-12 pr-4 py-3 bg-gray-800/50 border border-gray-700 rounded-lg text-white focus:outline-none focus:border-purple-500 transition-colors appearance-none cursor-pointer"
              >
                {statusOptions.map(option => (
                  <option key={option.value} value={option.value} className="bg-gray-800">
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
                ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg shadow-purple-500/50'
                : 'bg-gray-800/50 border border-gray-700 text-gray-300 hover:bg-gray-700/50 hover:border-purple-500/50'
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
            <div className="animate-spin rounded-full h-16 w-16 border-t-2 border-b-2 border-purple-500" />
          </div>
        ) : filteredSessions.length === 0 ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-xl p-12 text-center"
          >
            <p className="text-gray-300 text-lg">
              {searchTerm || statusFilter !== 'ALL' 
                ? 'No sessions match your filters'
                : 'No sessions yet. Create your first one!'}
            </p>
          </motion.div>
        ) : (
          filteredSessions.map((session, index) => {
            const isSender = session.sender_id === user?.user_id
            const isSelectable = selectionMode && isSender
            const isSelected = selectedSessions.has(session.session_id)
            
            return (
              <motion.div
                key={session.session_id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className="relative"
              >
                {isSelectable && (
                  <div className="absolute -left-3 top-1/2 -translate-y-1/2 z-10">
                    <input
                      type="checkbox"
                      checked={isSelected}
                      onChange={() => toggleSessionSelection(session.session_id)}
                      className="w-6 h-6 rounded border-2 border-purple-500 bg-gray-800 checked:bg-purple-500 checked:border-purple-500 cursor-pointer transition-all"
                    />
                  </div>
                )}
                <div className={`transition-all ${isSelectable ? 'ml-10' : ''} ${isSelected ? 'ring-2 ring-purple-500 rounded-xl' : ''}`}>
                  <SessionCard 
                    session={session} 
                    onUpdate={fetchSessions}
                    selectionMode={selectionMode}
                  />
                </div>
              </motion.div>
            )
          })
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
