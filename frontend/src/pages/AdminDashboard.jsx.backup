import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { FiUsers, FiActivity, FiShield, FiAlertTriangle, FiRefreshCw, FiTrash2, FiCheckCircle, FiXCircle, FiClock, FiFilter, FiTrendingUp } from 'react-icons/fi'
import { LineChart, Line, AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import toast from 'react-hot-toast'
import { adminAPI } from '../services/api'
import Layout from '../components/Layout'

const AdminDashboard = () => {
  const [loading, setLoading] = useState(true)
  const [summary, setSummary] = useState(null)
  const [users, setUsers] = useState([])
  const [sessions, setSessions] = useState([])
  const [securityInsights, setSecurityInsights] = useState(null)
  
  // Filters
  const [userSortBy, setUserSortBy] = useState('')
  const [sessionStatusFilter, setSessionStatusFilter] = useState('')
  const [usersLimit, setUsersLimit] = useState(10)
  const [sessionsLimit, setSessionsLimit] = useState(20)
  
  // Loading states
  const [loadingUsers, setLoadingUsers] = useState(false)
  const [loadingSessions, setLoadingSessions] = useState(false)
  const [loadingInsights, setLoadingInsights] = useState(false)

  useEffect(() => {
    fetchAllData()
  }, [])

  useEffect(() => {
    fetchUsers()
  }, [userSortBy, usersLimit])

  useEffect(() => {
    fetchSessions()
  }, [sessionStatusFilter, sessionsLimit])

  const fetchAllData = async () => {
    setLoading(true)
    await Promise.all([
      fetchSummary(),
      fetchUsers(),
      fetchSessions(),
      fetchSecurityInsights()
    ])
    setLoading(false)
  }

  const fetchSummary = async () => {
    try {
      const response = await adminAPI.getDashboardSummary()
      setSummary(response.data)
    } catch (error) {
      toast.error('Failed to load dashboard summary')
    }
  }

  const fetchUsers = async () => {
    try {
      setLoadingUsers(true)
      const response = await adminAPI.getUsers(userSortBy || null, usersLimit)
      setUsers(response.data.users)
    } catch (error) {
      toast.error('Failed to load users')
    } finally {
      setLoadingUsers(false)
    }
  }

  const fetchSessions = async () => {
    try {
      setLoadingSessions(true)
      const response = await adminAPI.getSessions(sessionStatusFilter || null, sessionsLimit)
      setSessions(response.data.sessions)
    } catch (error) {
      toast.error('Failed to load sessions')
    } finally {
      setLoadingSessions(false)
    }
  }

  const fetchSecurityInsights = async () => {
    try {
      setLoadingInsights(true)
      const response = await adminAPI.getSecurityInsights()
      setSecurityInsights(response.data)
    } catch (error) {
      toast.error('Failed to load security insights')
    } finally {
      setLoadingInsights(false)
    }
  }

  const handlePurgeData = async () => {
    const confirmed = window.confirm(
      '⚠️ DANGER: This will permanently delete ALL users (except admins) and ALL sessions. This action CANNOT be undone. Are you absolutely sure?'
    )
    
    if (!confirmed) return

    const doubleConfirm = window.confirm(
      '⚠️ FINAL WARNING: Type "DELETE" in the next prompt to confirm.'
    )
    
    if (!doubleConfirm) return

    const userInput = prompt('Type DELETE in capital letters to confirm:')
    
    if (userInput !== 'DELETE') {
      toast.error('Deletion cancelled - incorrect confirmation')
      return
    }

    try {
      setLoading(true)
      await adminAPI.purgeAllData()
      toast.success('All data has been purged')
      await fetchAllData()
    } catch (error) {
      toast.error('Failed to purge data: ' + (error.response?.data?.error || error.message))
    } finally {
      setLoading(false)
    }
  }

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A'
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const getStatusBadge = (status) => {
    const badges = {
      PENDING: { bg: 'bg-yellow-500/20', text: 'text-yellow-400', label: 'Pending' },
      ACTIVE: { bg: 'bg-blue-500/20', text: 'text-blue-400', label: 'Active' },
      COMPLETED: { bg: 'bg-green-500/20', text: 'text-green-400', label: 'Completed' },
      FAILED: { bg: 'bg-red-500/20', text: 'text-red-400', label: 'Failed' },
      EXPIRED: { bg: 'bg-gray-500/20', text: 'text-gray-400', label: 'Expired' },
    }
    
    const badge = badges[status] || { bg: 'bg-gray-500/20', text: 'text-gray-400', label: status }
    
    return (
      <span className={`px-2 py-1 rounded-full text-xs font-medium ${badge.bg} ${badge.text}`}>
        {badge.label}
      </span>
    )
  }

  const getSecurityLevelBadge = (level) => {
    const levels = {
      EXCELLENT: { color: 'text-green-400', icon: FiCheckCircle, label: 'Excellent' },
      GOOD: { color: 'text-blue-400', icon: FiShield, label: 'Good' },
      MODERATE: { color: 'text-yellow-400', icon: FiAlertTriangle, label: 'Moderate' },
      NEEDS_ATTENTION: { color: 'text-red-400', icon: FiXCircle, label: 'Needs Attention' },
    }
    
    const levelData = levels[level] || levels.MODERATE
    const Icon = levelData.icon
    
    return (
      <div className={`flex items-center ${levelData.color}`}>
        <Icon className="mr-2" />
        <span className="font-semibold">{levelData.label}</span>
      </div>
    )
  }

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="text-center">
            <div className="animate-spin rounded-full h-16 w-16 border-t-2 border-b-2 border-purple-500 mx-auto mb-4"></div>
            <p className="text-gray-400">Loading admin dashboard...</p>
          </div>
        </div>
      </Layout>
    )
  }

  return (
    <Layout>
      <div className="p-6 pt-24 space-y-6">
        {/* Header */}
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-white mb-2">Admin Dashboard</h1>
            <p className="text-gray-400">Manage users, monitor sessions, and track security</p>
          </div>
          <button
            onClick={handlePurgeData}
            className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg flex items-center transition-colors"
          >
            <FiTrash2 className="mr-2" />
            Purge All Data
          </button>
        </div>

        {/* Summary Cards */}
        {summary && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-xl p-6"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-400 text-sm">Total Users</p>
                  <p className="text-3xl font-bold text-white mt-1">{summary.total_users}</p>
                  <p className="text-green-400 text-xs mt-1">{summary.active_users} active</p>
                </div>
                <FiUsers className="text-purple-400 text-3xl" />
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="bg-gray-900/40 backdrop-blur-xl border border-blue-500/30 rounded-xl p-6"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-400 text-sm">Total Sessions</p>
                  <p className="text-3xl font-bold text-white mt-1">{summary.total_sessions}</p>
                  <p className="text-blue-400 text-xs mt-1">{summary.active_sessions} active</p>
                </div>
                <FiActivity className="text-blue-400 text-3xl" />
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="bg-gray-900/40 backdrop-blur-xl border border-red-500/30 rounded-xl p-6"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-400 text-sm">Failed Sessions</p>
                  <p className="text-3xl font-bold text-white mt-1">{summary.failed_sessions}</p>
                  <p className="text-red-400 text-xs mt-1">Potential MITM</p>
                </div>
                <FiAlertTriangle className="text-red-400 text-3xl" />
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              className="bg-gray-900/40 backdrop-blur-xl border border-green-500/30 rounded-xl p-6"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-400 text-sm">Total Files</p>
                  <p className="text-3xl font-bold text-white mt-1">{summary.total_files}</p>
                  <p className="text-green-400 text-xs mt-1">Encrypted</p>
                </div>
                <FiShield className="text-green-400 text-3xl" />
              </div>
            </motion.div>
          </div>
        )}

        {/* Security Insights */}
        {securityInsights && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
            className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-xl p-6"
          >
            <div className="flex justify-between items-center mb-6">
              <div>
                <h2 className="text-xl font-bold text-white flex items-center">
                  <FiShield className="mr-2" />
                  Security Insights
                </h2>
                <p className="text-gray-400 text-sm mt-1">MITM attack detection and security trends</p>
              </div>
              <button
                onClick={fetchSecurityInsights}
                disabled={loadingInsights}
                className="text-purple-400 hover:text-purple-300 disabled:opacity-50"
              >
                <FiRefreshCw className={loadingInsights ? 'animate-spin' : ''} />
              </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              {/* Security Score */}
              <div className="bg-gray-800/50 rounded-lg p-4">
                <div className="flex justify-between items-center mb-4">
                  <h3 className="text-white font-semibold">Security Score</h3>
                  {getSecurityLevelBadge(securityInsights.security_level)}
                </div>
                <div className="flex items-center justify-center">
                  <div className="relative w-32 h-32">
                    <svg className="transform -rotate-90 w-32 h-32">
                      <circle
                        cx="64"
                        cy="64"
                        r="56"
                        stroke="currentColor"
                        strokeWidth="8"
                        fill="none"
                        className="text-gray-700"
                      />
                      <circle
                        cx="64"
                        cy="64"
                        r="56"
                        stroke="currentColor"
                        strokeWidth="8"
                        fill="none"
                        strokeDasharray={`${2 * Math.PI * 56}`}
                        strokeDashoffset={`${2 * Math.PI * 56 * (1 - securityInsights.security_score / 100)}`}
                        className="text-purple-500"
                        strokeLinecap="round"
                      />
                    </svg>
                    <div className="absolute inset-0 flex items-center justify-center">
                      <span className="text-3xl font-bold text-white">{securityInsights.security_score}</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Session Stats */}
              <div className="bg-gray-800/50 rounded-lg p-4">
                <h3 className="text-white font-semibold mb-4">Session Statistics</h3>
                <ResponsiveContainer width="100%" height={160}>
                  <PieChart>
                    <Pie
                      data={[
                        { name: 'Successful', value: securityInsights.session_stats.successful, color: '#10b981' },
                        { name: 'Failed', value: securityInsights.session_stats.failed, color: '#ef4444' },
                        { name: 'In Progress', value: securityInsights.session_stats.in_progress, color: '#3b82f6' },
                      ]}
                      cx="50%"
                      cy="50%"
                      innerRadius={40}
                      outerRadius={60}
                      dataKey="value"
                      label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                    >
                      {[
                        { name: 'Successful', value: securityInsights.session_stats.successful, color: '#10b981' },
                        { name: 'Failed', value: securityInsights.session_stats.failed, color: '#ef4444' },
                        { name: 'In Progress', value: securityInsights.session_stats.in_progress, color: '#3b82f6' },
                      ].map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* MITM Attack Trend */}
            <div className="bg-gray-800/50 rounded-lg p-4">
              <h3 className="text-white font-semibold mb-4 flex items-center">
                <FiTrendingUp className="mr-2" />
                MITM Attack Trends (Last 30 Days)
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <AreaChart data={securityInsights.mitm_trend}>
                  <defs>
                    <linearGradient id="colorAttacks" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ef4444" stopOpacity={0.8}/>
                      <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis dataKey="date" stroke="#9ca3af" />
                  <YAxis stroke="#9ca3af" />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #4b5563' }}
                    labelStyle={{ color: '#f3f4f6' }}
                  />
                  <Area 
                    type="monotone" 
                    dataKey="attacks" 
                    stroke="#ef4444" 
                    fillOpacity={1} 
                    fill="url(#colorAttacks)" 
                  />
                </AreaChart>
              </ResponsiveContainer>
              <div className="mt-4 text-center">
                <p className="text-red-400 text-lg font-semibold">
                  {securityInsights.total_potential_attacks} Total Potential Attacks Detected
                </p>
              </div>
            </div>
          </motion.div>
        )}

        {/* Users Table */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
          className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-xl p-6"
        >
          <div className="flex justify-between items-center mb-6">
            <div>
              <h2 className="text-xl font-bold text-white flex items-center">
                <FiUsers className="mr-2" />
                User Management
              </h2>
              <p className="text-gray-400 text-sm mt-1">{users.length} users loaded</p>
            </div>
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <FiFilter className="text-gray-400" />
                <select
                  value={userSortBy}
                  onChange={(e) => setUserSortBy(e.target.value)}
                  className="bg-gray-800 text-white border border-gray-700 rounded-lg px-3 py-1 text-sm"
                >
                  <option value="">Default Sort</option>
                  <option value="files_sent">Top File Senders</option>
                  <option value="created_at">First Account Created</option>
                  <option value="last_login">Last Login</option>
                </select>
              </div>
              <select
                value={usersLimit}
                onChange={(e) => setUsersLimit(Number(e.target.value))}
                className="bg-gray-800 text-white border border-gray-700 rounded-lg px-3 py-1 text-sm"
              >
                <option value={10}>Show 10</option>
                <option value={25}>Show 25</option>
                <option value={50}>Show 50</option>
                <option value={100}>Show 100</option>
              </select>
              <button
                onClick={fetchUsers}
                disabled={loadingUsers}
                className="text-purple-400 hover:text-purple-300 disabled:opacity-50"
              >
                <FiRefreshCw className={loadingUsers ? 'animate-spin' : ''} />
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-700">
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Email</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Name</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Role</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Status</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Files Sent</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Sessions</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Created</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Last Login</th>
                </tr>
              </thead>
              <tbody>
                {loadingUsers ? (
                  <tr>
                    <td colSpan={8} className="text-center py-8">
                      <div className="flex items-center justify-center">
                        <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-purple-500"></div>
                      </div>
                    </td>
                  </tr>
                ) : users.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="text-center py-8 text-gray-400">
                      No users found
                    </td>
                  </tr>
                ) : (
                  users.map((user) => (
                    <tr key={user.id} className="border-b border-gray-800 hover:bg-gray-800/50 transition-colors">
                      <td className="py-3 px-4 text-white">{user.email}</td>
                      <td className="py-3 px-4 text-gray-300">{user.name || 'N/A'}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-1 bg-purple-500/20 text-purple-400 rounded-full text-xs">
                          {user.role}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        {user.is_active ? (
                          <span className="text-green-400">Active</span>
                        ) : (
                          <span className="text-red-400">Inactive</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-white font-semibold">{user.files_uploaded}</td>
                      <td className="py-3 px-4 text-gray-300">{user.sessions_sent + user.sessions_received}</td>
                      <td className="py-3 px-4 text-gray-400 text-sm">{formatDate(user.created_at)}</td>
                      <td className="py-3 px-4 text-gray-400 text-sm">{formatDate(user.last_login_at)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </motion.div>

        {/* Sessions Table */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-xl p-6"
        >
          <div className="flex justify-between items-center mb-6">
            <div>
              <h2 className="text-xl font-bold text-white flex items-center">
                <FiActivity className="mr-2" />
                Session Transactions
              </h2>
              <p className="text-gray-400 text-sm mt-1">{sessions.length} sessions loaded</p>
            </div>
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <FiFilter className="text-gray-400" />
                <select
                  value={sessionStatusFilter}
                  onChange={(e) => setSessionStatusFilter(e.target.value)}
                  className="bg-gray-800 text-white border border-gray-700 rounded-lg px-3 py-1 text-sm"
                >
                  <option value="">All Sessions</option>
                  <option value="IN_PROGRESS">In Progress</option>
                  <option value="COMPLETED">Completed</option>
                  <option value="FAILED">Failed/MITM</option>
                </select>
              </div>
              <select
                value={sessionsLimit}
                onChange={(e) => setSessionsLimit(Number(e.target.value))}
                className="bg-gray-800 text-white border border-gray-700 rounded-lg px-3 py-1 text-sm"
              >
                <option value={20}>Show 20</option>
                <option value={50}>Show 50</option>
                <option value={100}>Show 100</option>
              </select>
              <button
                onClick={fetchSessions}
                disabled={loadingSessions}
                className="text-purple-400 hover:text-purple-300 disabled:opacity-50"
              >
                <FiRefreshCw className={loadingSessions ? 'animate-spin' : ''} />
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-700">
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Session ID</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Sender</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Receiver</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Status</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">File</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Downloads</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Created</th>
                  <th className="text-left text-gray-400 font-medium py-3 px-4">Completed</th>
                </tr>
              </thead>
              <tbody>
                {loadingSessions ? (
                  <tr>
                    <td colSpan={8} className="text-center py-8">
                      <div className="flex items-center justify-center">
                        <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-purple-500"></div>
                      </div>
                    </td>
                  </tr>
                ) : sessions.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="text-center py-8 text-gray-400">
                      No sessions found
                    </td>
                  </tr>
                ) : (
                  sessions.map((session) => (
                    <tr key={session.session_id} className="border-b border-gray-800 hover:bg-gray-800/50 transition-colors">
                      <td className="py-3 px-4 text-purple-400 font-mono text-xs">
                        {session.session_id.substring(0, 8)}...
                      </td>
                      <td className="py-3 px-4 text-gray-300">
                        <div>{session.sender_email}</div>
                        <div className="text-xs text-gray-500">{session.sender_name || 'N/A'}</div>
                      </td>
                      <td className="py-3 px-4 text-gray-300">
                        <div>{session.receiver_email}</div>
                        <div className="text-xs text-gray-500">{session.receiver_name || 'N/A'}</div>
                      </td>
                      <td className="py-3 px-4">{getStatusBadge(session.status)}</td>
                      <td className="py-3 px-4 text-white">
                        <div>{session.file_name || 'N/A'}</div>
                        {session.file_size && (
                          <div className="text-xs text-gray-500">
                            {(session.file_size / 1024 / 1024).toFixed(2)} MB
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4 text-gray-300">
                        {session.download_count}/{session.max_downloads || '∞'}
                      </td>
                      <td className="py-3 px-4 text-gray-400 text-sm">{formatDate(session.created_at)}</td>
                      <td className="py-3 px-4 text-gray-400 text-sm">{formatDate(session.completed_at)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </motion.div>
      </div>
    </Layout>
  )
}

export default AdminDashboard
