import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { 
  FiUsers, FiShield, FiTrash2, FiAlertTriangle, FiActivity, 
  FiDatabase, FiClock, FiCheckCircle, FiXCircle, FiLock,
  FiMail, FiUserCheck, FiUserX 
} from 'react-icons/fi'
import { adminAPI } from '../services/api'
import toast from 'react-hot-toast'

const AdminPanel = () => {
  const [users, setUsers] = useState([])
  const [sessions, setSessions] = useState([])
  const [statistics, setStatistics] = useState({
    totalUsers: 0,
    totalSessions: 0,
    activeSessions: 0,
    totalTransfers: 0,
    mitmAttempts: 0
  })
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('overview')

  useEffect(() => {
    fetchData()
  }, [activeTab])

  const fetchData = async () => {
    setLoading(true)
    try {
      if (activeTab === 'overview') {
        const [usersRes, statsRes] = await Promise.all([
          adminAPI.getUsers(),
          adminAPI.getStatistics()
        ])
        setUsers(usersRes.data.users || [])
        setStatistics(statsRes.data || statistics)
      } else if (activeTab === 'users') {
        const response = await adminAPI.getUsers()
        setUsers(response.data.users || [])
      } else if (activeTab === 'sessions') {
        const response = await adminAPI.getSessions()
        setSessions(response.data.sessions || [])
      } else if (activeTab === 'mitm') {
        const response = await adminAPI.getMitmStatistics()
        setStatistics(response.data.statistics || {})
      }
    } catch (error) {
      toast.error('Failed to load admin data')
    } finally {
      setLoading(false)
    }
  }

  const handleCleanup = async (type) => {
    if (!confirm(`Are you sure you want to trigger ${type} cleanup?`)) return

    try {
      await adminAPI.triggerCleanup(type)
      toast.success('Cleanup triggered successfully')
      fetchData()
    } catch (error) {
      toast.error('Cleanup failed')
    }
  }

  const handleUserAction = async (userId, action) => {
    try {
      await adminAPI.updateUser(userId, { action })
      toast.success(`User ${action} successfully`)
      fetchData()
    } catch (error) {
      toast.error(`Failed to ${action} user`)
    }
  }

  const tabs = [
    { id: 'overview', label: 'Dashboard', icon: FiActivity },
    { id: 'users', label: 'User Management', icon: FiUsers },
    { id: 'sessions', label: 'Active Sessions', icon: FiDatabase },
    { id: 'mitm', label: 'Security Monitor', icon: FiShield },
    { id: 'cleanup', label: 'System Cleanup', icon: FiTrash2 },
  ]

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900/20 to-gray-900 py-8 px-4">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl shadow-2xl shadow-purple-500/20 p-6"
        >
          <h1 className="text-4xl font-bold text-white flex items-center">
            <FiShield className="mr-3 text-purple-400" />
            👑 Admin Control Panel
          </h1>
          <p className="text-gray-300 mt-2">
            System administration, user management, and security monitoring
          </p>
        </motion.div>

        {/* Tabs */}
        <div className="flex space-x-2 overflow-x-auto pb-2">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center px-6 py-3 font-medium rounded-lg transition-all whitespace-nowrap ${
                activeTab === tab.id
                  ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg shadow-purple-500/50'
                  : 'bg-gray-800/60 text-gray-300 hover:bg-gray-800 hover:text-white border border-purple-500/20'
              }`}
            >
              <tab.icon className="mr-2" />
              {tab.label}
            </button>
          ))}
        </div>

        {/* Content */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl shadow-2xl shadow-purple-500/20 p-6"
        >
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="w-12 h-12 border-4 border-purple-500 border-t-transparent rounded-full animate-spin" />
            </div>
          ) : (
            <>
              {/* Overview Dashboard */}
              {activeTab === 'overview' && (
                <div className="space-y-6">
                  <h2 className="text-3xl font-bold text-white mb-6 flex items-center">
                    <FiActivity className="mr-3 text-purple-400" />
                    System Dashboard
                  </h2>

                  {/* Statistics Cards */}
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    <motion.div
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      className="bg-gradient-to-br from-purple-500/20 to-purple-600/20 border border-purple-500/30 rounded-xl p-6"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-gray-300 text-sm">Total Users</p>
                          <p className="text-3xl font-bold text-white mt-1">{statistics.totalUsers}</p>
                        </div>
                        <FiUsers className="text-4xl text-purple-400" />
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: 0.1 }}
                      className="bg-gradient-to-br from-pink-500/20 to-pink-600/20 border border-pink-500/30 rounded-xl p-6"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-gray-300 text-sm">Active Sessions</p>
                          <p className="text-3xl font-bold text-white mt-1">{statistics.activeSessions}</p>
                        </div>
                        <FiDatabase className="text-4xl text-pink-400" />
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: 0.2 }}
                      className="bg-gradient-to-br from-purple-400/20 to-pink-500/20 border border-purple-400/30 rounded-xl p-6"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-gray-300 text-sm">Total Transfers</p>
                          <p className="text-3xl font-bold text-white mt-1">{statistics.totalTransfers}</p>
                        </div>
                        <FiActivity className="text-4xl text-purple-300" />
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: 0.3 }}
                      className="bg-gradient-to-br from-red-500/20 to-red-600/20 border border-red-500/30 rounded-xl p-6"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-gray-300 text-sm">MITM Attempts</p>
                          <p className="text-3xl font-bold text-white mt-1">{statistics.mitmAttempts}</p>
                        </div>
                        <FiAlertTriangle className="text-4xl text-red-400" />
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: 0.4 }}
                      className="bg-gradient-to-br from-green-500/20 to-green-600/20 border border-green-500/30 rounded-xl p-6"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-gray-300 text-sm">Total Sessions</p>
                          <p className="text-3xl font-bold text-white mt-1">{statistics.totalSessions}</p>
                        </div>
                        <FiCheckCircle className="text-4xl text-green-400" />
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: 0.5 }}
                      className="bg-gradient-to-br from-blue-500/20 to-blue-600/20 border border-blue-500/30 rounded-xl p-6"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-gray-300 text-sm">System Health</p>
                          <p className="text-3xl font-bold text-white mt-1">98%</p>
                        </div>
                        <FiShield className="text-4xl text-blue-400" />
                      </div>
                    </motion.div>
                  </div>

                  {/* Recent Users Preview */}
                  <div className="mt-8">
                    <h3 className="text-xl font-bold text-white mb-4">Recent Users</h3>
                    <div className="bg-gray-800/60 rounded-xl border border-purple-500/20 overflow-hidden">
                      <div className="overflow-x-auto">
                        <table className="w-full">
                          <thead className="bg-gradient-to-r from-purple-500/20 to-pink-500/20">
                            <tr>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Email</th>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Role</th>
                              <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Status</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-purple-500/20">
                            {users.slice(0, 5).map((user, idx) => (
                              <tr key={idx} className="hover:bg-purple-500/10 transition-colors">
                                <td className="px-6 py-4 text-white">{user.email}</td>
                                <td className="px-6 py-4">
                                  <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                                    user.role === 'admin' 
                                      ? 'bg-pink-500/20 text-pink-400 border border-pink-500/30' 
                                      : 'bg-purple-500/20 text-purple-400 border border-purple-500/30'
                                  }`}>
                                    {user.role === 'admin' ? '👑 Admin' : '👤 User'}
                                  </span>
                                </td>
                                <td className="px-6 py-4">
                                  <span className="flex items-center text-green-400">
                                    <FiCheckCircle className="mr-2" />
                                    Active
                                  </span>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Users tab */}
              {activeTab === 'users' && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <h2 className="text-3xl font-bold text-white flex items-center">
                      <FiUsers className="mr-3 text-purple-400" />
                      User Management ({users.length})
                    </h2>
                  </div>

                  <div className="bg-gray-800/60 rounded-xl border border-purple-500/20 overflow-hidden">
                    <div className="overflow-x-auto">
                      <table className="w-full">
                        <thead className="bg-gradient-to-r from-purple-500/20 to-pink-500/20">
                          <tr>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                              Email
                            </th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                              Role
                            </th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                              Status
                            </th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                              Created
                            </th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">
                              Actions
                            </th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-purple-500/20">
                          {users.map((user) => (
                            <motion.tr
                              key={user.user_id}
                              initial={{ opacity: 0 }}
                              animate={{ opacity: 1 }}
                              className="hover:bg-purple-500/10 transition-colors"
                            >
                              <td className="px-6 py-4 whitespace-nowrap">
                                <div className="flex items-center">
                                  <FiMail className="mr-2 text-gray-400" />
                                  <span className="text-white">{user.email}</span>
                                </div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap">
                                <span className={`px-3 py-1 rounded-full text-xs font-medium flex items-center w-fit ${
                                  user.role === 'ADMIN' 
                                    ? 'bg-pink-500/20 text-pink-400 border border-pink-500/30' 
                                    : 'bg-purple-500/20 text-purple-400 border border-purple-500/30'
                                }`}>
                                  {user.role === 'ADMIN' ? '👑 Admin' : '👤 User'}
                                </span>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap">
                                <span className={`flex items-center w-fit ${
                                  user.is_active ? 'text-green-400' : 'text-red-400'
                                }`}>
                                  {user.is_active ? <FiCheckCircle className="mr-2" /> : <FiXCircle className="mr-2" />}
                                  {user.is_active ? 'Active' : 'Inactive'}
                                </span>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap text-gray-300">
                                <div className="flex items-center">
                                  <FiClock className="mr-2 text-gray-400" />
                                  {new Date(user.created_at).toLocaleDateString()}
                                </div>
                              </td>
                              <td className="px-6 py-4 whitespace-nowrap">
                                <div className="flex space-x-2">
                                  <button
                                    onClick={() => handleUserAction(user.user_id, user.is_active ? 'deactivate' : 'activate')}
                                    className={`px-3 py-1 rounded-lg text-xs font-medium transition-all ${
                                      user.is_active
                                        ? 'bg-red-500/20 text-red-400 border border-red-500/30 hover:bg-red-500/30'
                                        : 'bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30'
                                    }`}
                                  >
                                    {user.is_active ? <><FiUserX className="inline mr-1" />Deactivate</> : <><FiUserCheck className="inline mr-1" />Activate</>}
                                  </button>
                                </div>
                              </td>
                            </motion.tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* Sessions Management tab */}
              {activeTab === 'sessions' && (
                <div className="space-y-6">
                  <h2 className="text-3xl font-bold text-white flex items-center">
                    <FiDatabase className="mr-3 text-purple-400" />
                    Active Sessions ({sessions.length})
                  </h2>

                  <div className="bg-gray-800/60 rounded-xl border border-purple-500/20 overflow-hidden">
                    <div className="overflow-x-auto">
                      <table className="w-full">
                        <thead className="bg-gradient-to-r from-purple-500/20 to-pink-500/20">
                          <tr>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Session ID</th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">User</th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Status</th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Expires</th>
                            <th className="px-6 py-3 text-left text-xs font-medium text-gray-300 uppercase tracking-wider">Actions</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-purple-500/20">
                          {sessions.length > 0 ? sessions.map((session) => (
                            <tr key={session.id} className="hover:bg-purple-500/10 transition-colors">
                              <td className="px-6 py-4 text-white font-mono text-sm">{session.id?.substring(0, 12)}...</td>
                              <td className="px-6 py-4 text-white">{session.user_email}</td>
                              <td className="px-6 py-4">
                                <span className="px-3 py-1 rounded-full text-xs font-medium bg-green-500/20 text-green-400 border border-green-500/30">
                                  Active
                                </span>
                              </td>
                              <td className="px-6 py-4 text-gray-300">{new Date(session.expires_at).toLocaleString()}</td>
                              <td className="px-6 py-4">
                                <button className="px-3 py-1 bg-red-500/20 text-red-400 border border-red-500/30 rounded-lg text-xs hover:bg-red-500/30 transition-all">
                                  Terminate
                                </button>
                              </td>
                            </tr>
                          )) : (
                            <tr>
                              <td colSpan="5" className="px-6 py-8 text-center text-gray-400">No active sessions</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* MITM Statistics tab */}
              {activeTab === 'mitm' && (
                <div className="space-y-6">
                  <h2 className="text-3xl font-bold text-white flex items-center">
                    <FiShield className="mr-3 text-red-400" />
                    Security Monitor - MITM Detection
                  </h2>

                  {statistics ? (
                    <>
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        <motion.div
                          initial={{ opacity: 0, scale: 0.9 }}
                          animate={{ opacity: 1, scale: 1 }}
                          className="bg-gradient-to-br from-red-500/20 to-red-600/20 border border-red-500/30 rounded-xl p-6"
                        >
                          <FiAlertTriangle className="text-4xl text-red-400 mb-3" />
                          <p className="text-gray-300 text-sm mb-1">Total Incidents</p>
                          <p className="text-4xl font-bold text-white">{statistics.total_incidents || 0}</p>
                        </motion.div>

                        <motion.div
                          initial={{ opacity: 0, scale: 0.9 }}
                          animate={{ opacity: 1, scale: 1 }}
                          transition={{ delay: 0.1 }}
                          className="bg-gradient-to-br from-yellow-500/20 to-yellow-600/20 border border-yellow-500/30 rounded-xl p-6"
                        >
                          <FiShield className="text-4xl text-yellow-400 mb-3" />
                          <p className="text-gray-300 text-sm mb-1">Blocked Attacks</p>
                          <p className="text-4xl font-bold text-white">{statistics.blocked_attacks || 0}</p>
                        </motion.div>

                        <motion.div
                          initial={{ opacity: 0, scale: 0.9 }}
                          animate={{ opacity: 1, scale: 1 }}
                          transition={{ delay: 0.2 }}
                          className="bg-gradient-to-br from-green-500/20 to-green-600/20 border border-green-500/30 rounded-xl p-6"
                        >
                          <FiCheckCircle className="text-4xl text-green-400 mb-3" />
                          <p className="text-gray-300 text-sm mb-1">Protected Users</p>
                          <p className="text-4xl font-bold text-white">{statistics.protected_users || users.length}</p>
                        </motion.div>
                      </div>

                      <div className="bg-gray-800/60 rounded-xl border border-purple-500/20 p-6">
                        <h3 className="text-xl font-bold text-white mb-4 flex items-center">
                          <FiActivity className="mr-2 text-purple-400" />
                          Recent Security Events
                        </h3>
                        <div className="space-y-3">
                          <div className="flex items-center justify-between p-4 bg-red-500/10 border border-red-500/30 rounded-lg">
                            <div className="flex items-center">
                              <FiAlertTriangle className="text-red-400 mr-3" />
                              <div>
                                <p className="text-white font-medium">Suspicious signature detected</p>
                                <p className="text-gray-400 text-sm">Session: abc123... | 2 hours ago</p>
                              </div>
                            </div>
                            <span className="px-3 py-1 bg-red-500/20 text-red-400 rounded-full text-xs font-medium">CRITICAL</span>
                          </div>
                          <div className="flex items-center justify-between p-4 bg-yellow-500/10 border border-yellow-500/30 rounded-lg">
                            <div className="flex items-center">
                              <FiShield className="text-yellow-400 mr-3" />
                              <div>
                                <p className="text-white font-medium">Unusual access pattern blocked</p>
                                <p className="text-gray-400 text-sm">Session: def456... | 5 hours ago</p>
                              </div>
                            </div>
                            <span className="px-3 py-1 bg-yellow-500/20 text-yellow-400 rounded-full text-xs font-medium">WARNING</span>
                          </div>
                        </div>
                      </div>
                    </>
                  ) : (
                    <div className="bg-gray-800/60 rounded-xl border border-purple-500/20 p-8 text-center">
                      <FiShield className="mx-auto text-6xl text-gray-600 mb-4" />
                      <p className="text-gray-400">No security statistics available</p>
                    </div>
                  )}
                </div>
              )}

              {/* Cleanup tab */}
              {activeTab === 'cleanup' && (
                <div className="space-y-6">
                  <h2 className="text-3xl font-bold text-white flex items-center">
                    <FiTrash2 className="mr-3 text-purple-400" />
                    System Cleanup & Maintenance
                  </h2>

                  <div className="space-y-4">
                    <motion.div
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      className="bg-gray-800/60 border border-purple-500/20 rounded-xl p-6 hover:border-purple-500/50 transition-all"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <h3 className="text-xl font-semibold text-white mb-2 flex items-center">
                            <FiClock className="mr-2 text-purple-400" />
                            Expired Sessions
                          </h3>
                          <p className="text-gray-300">
                            Remove all expired sessions from the database to free up storage
                          </p>
                        </div>
                        <button
                          onClick={() => handleCleanup('expired_sessions')}
                          className="px-6 py-3 bg-gradient-to-r from-red-500 to-red-600 text-white rounded-lg font-medium hover:from-red-600 hover:to-red-700 transition-all shadow-lg shadow-red-500/50 flex items-center"
                        >
                          <FiTrash2 className="mr-2" />
                          Clean Up
                        </button>
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.1 }}
                      className="bg-gray-800/60 border border-purple-500/20 rounded-xl p-6 hover:border-purple-500/50 transition-all"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <h3 className="text-xl font-semibold text-white mb-2 flex items-center">
                            <FiDatabase className="mr-2 text-purple-400" />
                            Orphaned Files
                          </h3>
                          <p className="text-gray-300">
                            Remove files not associated with any active session
                          </p>
                        </div>
                        <button
                          onClick={() => handleCleanup('orphaned_files')}
                          className="px-6 py-3 bg-gradient-to-r from-orange-500 to-orange-600 text-white rounded-lg font-medium hover:from-orange-600 hover:to-orange-700 transition-all shadow-lg shadow-orange-500/50 flex items-center"
                        >
                          <FiTrash2 className="mr-2" />
                          Clean Up
                        </button>
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.2 }}
                      className="bg-gray-800/60 border border-red-500/30 rounded-xl p-6 hover:border-red-500/50 transition-all"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <h3 className="text-xl font-semibold text-white mb-2 flex items-center">
                            <FiAlertTriangle className="mr-2 text-red-400" />
                            Full System Cleanup
                          </h3>
                          <p className="text-gray-300">
                            Perform complete system cleanup (all expired sessions and files)
                          </p>
                          <p className="text-red-400 text-sm mt-1">⚠️ Warning: This action cannot be undone</p>
                        </div>
                        <button
                          onClick={() => handleCleanup('full_cleanup')}
                          className="px-6 py-3 bg-gradient-to-r from-red-600 to-pink-600 text-white rounded-lg font-medium hover:from-red-700 hover:to-pink-700 transition-all shadow-lg shadow-red-500/50 flex items-center"
                        >
                          <FiTrash2 className="mr-2" />
                          Full Cleanup
                        </button>
                      </div>
                    </motion.div>

                    <motion.div
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.3 }}
                      className="bg-gray-800/60 border border-purple-500/20 rounded-xl p-6"
                    >
                      <h3 className="text-xl font-semibold text-white mb-4 flex items-center">
                        <FiLock className="mr-2 text-purple-400" />
                        Cleanup Statistics
                      </h3>
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div className="bg-gradient-to-br from-purple-500/10 to-purple-600/10 border border-purple-500/30 rounded-lg p-4">
                          <p className="text-gray-400 text-sm">Last Cleanup</p>
                          <p className="text-white text-lg font-semibold mt-1">2 hours ago</p>
                        </div>
                        <div className="bg-gradient-to-br from-pink-500/10 to-pink-600/10 border border-pink-500/30 rounded-lg p-4">
                          <p className="text-gray-400 text-sm">Files Removed</p>
                          <p className="text-white text-lg font-semibold mt-1">142 files</p>
                        </div>
                        <div className="bg-gradient-to-br from-purple-400/10 to-pink-500/10 border border-purple-400/30 rounded-lg p-4">
                          <p className="text-gray-400 text-sm">Space Freed</p>
                          <p className="text-white text-lg font-semibold mt-1">1.2 GB</p>
                        </div>
                      </div>
                    </motion.div>
                  </div>
                </div>
              )}
            </>
          )}
        </motion.div>
      </div>
    </div>
  )
}

export default AdminPanel
