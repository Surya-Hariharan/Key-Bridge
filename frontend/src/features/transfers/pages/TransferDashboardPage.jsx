import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { FiPlus, FiLayers, FiUsers, FiClock, FiTrendingUp, FiLogIn } from 'react-icons/fi'
import { useAuthStore } from '../../auth/auth-store.js'
import { transferAPI } from '../../../api/transfers.js'
import toast from 'react-hot-toast'
import CreateTransferDialog from '../components/CreateTransferDialog.jsx'
import JoinTransferDialog from '../components/JoinTransferDialog.jsx'
import TransferCard from '../components/TransferCard.jsx'

const TransferDashboardPage = () => {
  const { user } = useAuthStore()
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [showJoinModal, setShowJoinModal] = useState(false)
  const [stats, setStats] = useState({
    total: 0,
    active: 0,
    completed: 0,
    suspended: 0
  })

  const isAdmin = user?.role === 'ADMIN'

  useEffect(() => {
    fetchSessions()
  }, [])

  const fetchSessions = async () => {
    try {
      const response = await transferAPI.getAll()
      const sessionData = response.data.sessions || []
      setSessions(sessionData)
      
      // Calculate stats
      setStats({
        total: sessionData.length,
        active: sessionData.filter(s => s.status === 'ACTIVE').length,
        completed: sessionData.filter(s => s.status === 'COMPLETED').length,
        suspended: sessionData.filter(s => s.status === 'SUSPENDED').length,
      })
    } catch (error) {
      toast.error('Failed to load sessions')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateSession = () => {
    setShowCreateModal(true)
  }

  const handleSessionCreated = () => {
    setShowCreateModal(false)
    fetchSessions()
    toast.success('Session created successfully!')
  }

  const handleSessionJoined = (sessionData) => {
    setShowJoinModal(false)
    fetchSessions() // Refresh the list
    toast.success(`Joined session: ${sessionData.file_name}`)
  }

  const statCards = [
    { label: 'Total Sessions', value: stats.total, icon: FiLayers, color: 'from-blue-500 to-blue-600' },
    { label: 'Active', value: stats.active, icon: FiTrendingUp, color: 'from-green-500 to-green-600' },
    { label: 'Completed', value: stats.completed, icon: FiClock, color: 'from-purple-500 to-purple-600' },
    { label: 'Suspended', value: stats.suspended, icon: FiUsers, color: 'from-orange-500 to-orange-600' },
  ]

  return (
    <div className="space-y-6 pb-8 pt-20">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white">
            Welcome back, {user?.name || user?.email?.split('@')[0]}!
          </h1>
          <p className="text-gray-300 mt-1">
            {isAdmin ? 'Admin access: Use Admin Dashboard for full controls' : "Here's what's happening with your secure transfers"}
          </p>
        </div>
        {!isAdmin && (
          <div className="flex gap-3">
            <button
              onClick={() => setShowJoinModal(true)}
              className="px-6 py-3 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-blue-500/50 transition-all flex items-center"
            >
              <FiLogIn className="mr-2" />
              Join Session
            </button>
            <button
              onClick={handleCreateSession}
              className="px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/50 transition-all flex items-center"
            >
              <FiPlus className="mr-2" />
              New Session
            </button>
          </div>
        )}
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 rounded-lg">
        {statCards.map((stat, index) => (
          <motion.div
            key={index}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
            className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/20 rounded-2xl p-6 hover:shadow-xl hover:shadow-purple-500/20 transition-all"
          >
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-400 text-sm font-medium mb-1">
                  {stat.label}
                </p>
                <p className="text-3xl font-bold text-white">
                  {stat.value}
                </p>
              </div>
              <div className={`w-16 h-16 rounded-2xl bg-gradient-to-br ${stat.color} flex items-center justify-center`}>
                <stat.icon className="text-white" size={28} />
              </div>
            </div>
          </motion.div>
        ))}
      </div>

      {/* Recent sessions */}
      <div className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/20 rounded-2xl p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-2xl font-bold text-white">
            Recent Sessions
          </h2>
        </div>

        {loading ? (
          <div className="flex justify-center py-12">
            <div className="spinner" />
          </div>
        ) : sessions.length === 0 ? (
          <div className="text-center py-12">
            <FiLayers className="mx-auto text-gray-400 mb-4" size={48} />
            <p className="text-gray-300 mb-4">
              No sessions yet. Create your first secure transfer!
            </p>
            <button
              onClick={handleCreateSession}
              className="px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/50 transition-all"
            >
              Create Session
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            {sessions.slice(0, 5).map((session) => (
              <TransferCard
                key={session.session_id}
                session={session}
                onUpdate={fetchSessions}
              />
            ))}
          </div>
        )}
      </div>

      {/* Create session modal */}
      {showCreateModal && (
        <CreateTransferDialog
          onClose={() => setShowCreateModal(false)}
          onSuccess={handleSessionCreated}
        />
      )}
      
      {/* Join session modal */}
      {showJoinModal && (
        <JoinTransferDialog
          isOpen={showJoinModal}
          onClose={() => setShowJoinModal(false)}
          onSessionJoined={handleSessionJoined}
        />
      )}
    </div>
  )
}

export default TransferDashboardPage
