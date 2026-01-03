import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  FiUsers, FiActivity, FiShield, FiAlertTriangle, FiRefreshCw, 
  FiTrash2, FiCheckCircle, FiXCircle, FiClock, FiFilter, 
  FiTrendingUp, FiDatabase, FiUserX, FiSearch, FiDownload,
  FiEye, FiEyeOff, FiMoreVertical, FiEdit, FiLock, FiUserCheck,
  FiFileText
} from 'react-icons/fi'
import { 
  LineChart, Line, AreaChart, Area, BarChart, Bar, 
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer 
} from 'recharts'
import toast from 'react-hot-toast'
import { adminAPI } from '../services/api'

const AdminDashboard = ({ activeTab = 'users' }) => {
  const [currentTab, setCurrentTab] = useState(activeTab)
  const [loading, setLoading] = useState(true)
  
  // Purge modal state
  const [showPurgeModal, setShowPurgeModal] = useState(false)
  const [purgeConfirmText, setPurgeConfirmText] = useState('')
  
  // Activity logs modal state
  const [showActivityModal, setShowActivityModal] = useState(false)
  const [activityLogs, setActivityLogs] = useState([])
  const [activityUserId, setActivityUserId] = useState(null)
  const [loadingActivity, setLoadingActivity] = useState(false)
  
  // Suspension modal state
  const [showSuspendModal, setShowSuspendModal] = useState(false)
  const [suspendUserId, setSuspendUserId] = useState(null)
  const [suspendReason, setSuspendReason] = useState('')
  
  // Summary data
  const [summary, setSummary] = useState(null)
  
  // User data
  const [users, setUsers] = useState([])
  const [userStats, setUserStats] = useState({})
  const [userFilter, setUserFilter] = useState('all') // all, top_senders, first_account, oldest, newest
  const [userSearchQuery, setUserSearchQuery] = useState('')
  const [loadingUsers, setLoadingUsers] = useState(false)
  
  // Session data
  const [sessions, setSessions] = useState([])
  const [sessionFilter, setSessionFilter] = useState('all') // all, in_progress, completed, failed
  const [sessionSearchQuery, setSessionSearchQuery] = useState('')
  const [loadingSessions, setLoadingSessions] = useState(false)
  
  // Security/MITM data
  const [mitmStats, setMitmStats] = useState(null)
  const [securityInsights, setSecurityInsights] = useState(null)
  const [loadingMitm, setLoadingMitm] = useState(false)

  // Live status tracking
  const [onlineUsers, setOnlineUsers] = useState(new Set())

  useEffect(() => {
    setCurrentTab(activeTab)
  }, [activeTab])

  useEffect(() => {
    fetchAllData()
    
    // Set up polling for live status (every 30 seconds)
    const interval = setInterval(() => {
      fetchSummary()
      if (currentTab === 'users') fetchUsers()
      if (currentTab === 'sessions') fetchSessions()
    }, 30000)
    
    return () => clearInterval(interval)
  }, [currentTab])

  useEffect(() => {
    if (currentTab === 'users') fetchUsers()
  }, [userFilter, currentTab])

  useEffect(() => {
    if (currentTab === 'sessions') fetchSessions()
  }, [sessionFilter, currentTab])

  const fetchAllData = async () => {
    setLoading(true)
    await Promise.all([
      fetchSummary(),
      fetchUsers(),
      fetchSessions(),
      fetchMitmStats(),
      fetchSecurityInsights()
    ])
    setLoading(false)
  }

  const fetchSummary = async () => {
    try {
      const response = await adminAPI.getDashboardSummary()
      setSummary(response.data)
      
      // Extract online users from last_login_at timestamps
      if (response.data.users) {
        const now = new Date()
        const onlineThreshold = 60 * 1000 // 1 minute (heartbeat is every 30s)
        const online = new Set()
        response.data.users.forEach(user => {
          const lastLogin = new Date(user.last_login_at)
          if (user.last_login_at && now - lastLogin < onlineThreshold) {
            online.add(user.id)
          }
        })
        setOnlineUsers(online)
      }
    } catch (error) {
      console.error('Failed to load summary:', error)
    }
  }

  const fetchUsers = async () => {
    try {
      setLoadingUsers(true)
      
      let sortBy = null
      let limit = 100
      
      switch (userFilter) {
        case 'top_senders':
          sortBy = 'sessions_sent'
          limit = 20
          break
        case 'first_account':
          sortBy = 'created_at_asc'
          limit = 1
          break
        case 'oldest':
          sortBy = 'created_at_asc'
          break
        case 'newest':
          sortBy = 'created_at_desc'
          break
        default:
          sortBy = null
      }
      
      const response = await adminAPI.getUsers(sortBy, limit)
      setUsers(response.data.users || [])
      
      // Calculate user statistics
      const stats = {
        totalUsers: response.data.users?.length || 0,
        activeUsers: response.data.users?.filter(u => onlineUsers.has(u.id)).length || 0,
        admins: response.data.users?.filter(u => u.role === 'ADMIN').length || 0,
      }
      setUserStats(stats)
    } catch (error) {
      console.error('Failed to load users:', error)
      console.error('Error response:', error.response?.data)
      const errorMsg = error.response?.data?.detail || error.response?.data?.error || 'Failed to load users'
      toast.error(errorMsg)
    } finally {
      setLoadingUsers(false)
    }
  }

  const fetchSessions = async () => {
    try {
      setLoadingSessions(true)
      
      let statusFilter = null
      
      switch (sessionFilter) {
        case 'in_progress':
          statusFilter = 'PENDING,IN_PROGRESS'
          break
        case 'completed':
          statusFilter = 'COMPLETED'
          break
        case 'failed':
          statusFilter = 'FAILED,EXPIRED'
          break
        default:
          statusFilter = null
      }
      
      const response = await adminAPI.getSessions(statusFilter, 200)
      setSessions(response.data.sessions || [])
    } catch (error) {
      console.error('Failed to load sessions:', error)
      console.error('Error response:', error.response?.data)
      const errorMsg = error.response?.data?.detail || error.response?.data?.error || 'Failed to load sessions'
      toast.error(errorMsg)
    } finally {
      setLoadingSessions(false)
    }
  }

  const fetchMitmStats = async () => {
    try {
      setLoadingMitm(true)
      const response = await adminAPI.getMitmStatistics()
      setMitmStats(response.data)
    } catch (error) {
      console.error('Failed to load MITM stats:', error)
    } finally {
      setLoadingMitm(false)
    }
  }

  const fetchSecurityInsights = async () => {
    try {
      const response = await adminAPI.getSecurityInsights()
      setSecurityInsights(response.data)
    } catch (error) {
      console.error('Failed to load security insights:', error)
    }
  }

  const handleDeleteUser = async (userId) => {
    console.log('Attempting to delete user:', userId)
    
    const confirmed = window.confirm(
      'Are you sure you want to delete this user? This will:\n' +
      '1. Log them out immediately\n' +
      '2. Delete all their data from the database\n' +
      '3. Prevent them from logging in again\n\n' +
      'This action CANNOT be undone!'
    )
    
    if (!confirmed) return
    
    try {
      console.log('Calling deleteUser API with userId:', userId)
      await adminAPI.deleteUser(userId)
      toast.success('User deleted successfully')
      fetchUsers()
      fetchSummary()
    } catch (error) {
      console.error('Delete user error:', error)
      console.error('Error response:', error.response?.data)
      const errorMsg = error.response?.data?.detail || error.response?.data?.error || 'Failed to delete user'
      toast.error(errorMsg)
    }
  }

  const handleDeleteSession = async (sessionId) => {
    const confirmed = window.confirm(
      'Are you sure you want to delete this session?\n' +
      'This action will:\n' +
      '1. Archive the session data\n' +
      '2. Remove it from active sessions\n\n' +
      'This action CANNOT be undone!'
    )
    
    if (!confirmed) return

    try {
      await adminAPI.deleteSession(sessionId)
      toast.success('Session deleted successfully')
      await fetchSessions()
      await fetchSummary()
    } catch (error) {
      const errorMsg = error.response?.data?.error || 'Failed to delete session'
      toast.error(errorMsg)
    }
  }

  const handleSuspendUser = (userId) => {
    setSuspendUserId(userId)
    setSuspendReason('')
    setShowSuspendModal(true)
  }
  
  const confirmSuspendUser = async () => {
    if (!suspendUserId) return
    
    try {
      await adminAPI.suspendUser(suspendUserId, suspendReason || 'Admin action')
      toast.success('User suspended successfully')
      setShowSuspendModal(false)
      setSuspendUserId(null)
      setSuspendReason('')
      fetchUsers()
      fetchSummary()
    } catch (error) {
      const errorMsg = error.response?.data?.error || 'Failed to suspend user'
      toast.error(errorMsg)
    }
  }

  const handleActivateUser = async (userId) => {
    const confirmed = window.confirm('Are you sure you want to activate this user account?')
    if (!confirmed) return
    
    try {
      await adminAPI.activateUser(userId)
      toast.success('User activated successfully')
      fetchUsers()
      fetchSummary()
    } catch (error) {
      const errorMsg = error.response?.data?.error || 'Failed to activate user'
      toast.error(errorMsg)
    }
  }

  const handleViewActivity = async (userId) => {
    setActivityUserId(userId)
    setShowActivityModal(true)
    setLoadingActivity(true)
    
    try {
      const response = await adminAPI.getUserActivity(userId, 50)
      setActivityLogs(response.data.activity_logs || [])
    } catch (error) {
      console.error('Failed to load activity logs:', error)
      toast.error('Failed to load activity logs')
      setActivityLogs([])
    } finally {
      setLoadingActivity(false)
    }
  }

  const handleExportSessions = async (format) => {
    const days = window.prompt('Enter number of days (default 30):', '30')
    if (days === null) return
    
    try {
      toast.loading('Generating report...')
      const response = await adminAPI.exportSessionReport(format, parseInt(days) || 30)
      
      if (format === 'csv') {
        const url = window.URL.createObjectURL(response.data)
        const link = document.createElement('a')
        link.href = url
        link.setAttribute('download', `sessions_report_${days}days.csv`)
        document.body.appendChild(link)
        link.click()
        link.remove()
        toast.dismiss()
        toast.success('Report downloaded successfully')
      } else {
        console.log('Session Report:', response.data)
        toast.dismiss()
        toast.success(`Report generated: ${response.data.total} sessions`)
      }
    } catch (error) {
      toast.dismiss()
      toast.error('Failed to generate report')
    }
  }

  const handleExportUsers = async (format) => {
    try {
      toast.loading('Generating report...')
      const response = await adminAPI.exportUserReport(format)
      
      if (format === 'csv') {
        const url = window.URL.createObjectURL(response.data)
        const link = document.createElement('a')
        link.href = url
        link.setAttribute('download', 'users_report.csv')
        document.body.appendChild(link)
        link.click()
        link.remove()
        toast.dismiss()
        toast.success('Report downloaded successfully')
      } else {
        console.log('User Report:', response.data)
        toast.dismiss()
        toast.success(`Report generated: ${response.data.total} users`)
      }
    } catch (error) {
      toast.dismiss()
      toast.error('Failed to generate report')
    }
  }

  const handlePurgeAllUsers = () => {
    setShowPurgeModal(true)
    setPurgeConfirmText('')
  }

  const confirmPurgeAll = async () => {
    if (purgeConfirmText !== 'DELETE ALL') {
      toast.error('Please type "DELETE ALL" exactly to confirm')
      return
    }
    
    try {
      await adminAPI.purgeAllData()
      toast.success('All data purged successfully')
      setShowPurgeModal(false)
      setPurgeConfirmText('')
      fetchAllData()
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to purge data')
    }
  }

  const cancelPurge = () => {
    setShowPurgeModal(false)
    setPurgeConfirmText('')
  }

  const handleRefresh = () => {
    if (currentTab === 'users') {
      fetchUsers()
      fetchSummary()
    } else {
      fetchSessions()
      fetchMitmStats()
    }
  }

  // Filter users based on search query
  const filteredUsers = users.filter(user => 
    user.email?.toLowerCase().includes(userSearchQuery.toLowerCase()) ||
    user.id?.toString().includes(userSearchQuery)
  )

  // Filter sessions based on search query
  const filteredSessions = sessions.filter(session => 
    session.sender_email?.toLowerCase().includes(sessionSearchQuery.toLowerCase()) ||
    session.receiver_email?.toLowerCase().includes(sessionSearchQuery.toLowerCase()) ||
    session.session_id?.toString().includes(sessionSearchQuery)
  )

  const getStatusBadge = (status) => {
    const statusConfig = {
      PENDING: { icon: FiClock, color: 'yellow', text: 'Pending' },
      IN_PROGRESS: { icon: FiActivity, color: 'blue', text: 'In Progress' },
      COMPLETED: { icon: FiCheckCircle, color: 'green', text: 'Completed' },
      FAILED: { icon: FiXCircle, color: 'red', text: 'Failed' },
      EXPIRED: { icon: FiClock, color: 'gray', text: 'Expired' },
    }
    
    const config = statusConfig[status] || statusConfig.PENDING
    const Icon = config.icon
    
    return (
      <span className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-${config.color}-500/20 text-${config.color}-400 border border-${config.color}-500/30`}>
        <Icon size={12} />
        {config.text}
      </span>
    )
  }

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A'
    const date = new Date(dateString)
    return date.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const formatRelativeTime = (dateString) => {
    if (!dateString) return 'Never'
    const date = new Date(dateString)
    const now = new Date()
    const diffMs = now - date
    const diffMins = Math.floor(diffMs / 60000)
    
    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffMins < 1440) return `${Math.floor(diffMins / 60)}h ago`
    return `${Math.floor(diffMins / 1440)}d ago`
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="text-center">
          <FiRefreshCw className="w-12 h-12 text-purple-500 animate-spin mx-auto mb-4" />
          <p className="text-gray-400">Loading admin dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-gray-900 to-slate-900 text-white pt-16">
      <div className="container mx-auto px-4 max-w-7xl py-8">
        {/* Unified Dashboard Canvas */}
        <div className="bg-gradient-to-br from-gray-900/90 via-slate-900/90 to-gray-900/90 border-2 border-purple-500/40 rounded-3xl p-8 shadow-2xl shadow-purple-900/20 backdrop-blur-sm overflow-hidden">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-6"
          >
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-4xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent mb-2">
                Admin Dashboard
              </h1>
              <p className="text-gray-400">Manage users, sessions, and security</p>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={() => handleExportUsers('csv')}
                className="px-4 py-2 bg-green-500/20 border border-green-500/30 text-green-400 rounded-lg hover:bg-green-500/30 transition-colors flex items-center gap-2"
                title="Export users to CSV"
              >
                <FiDownload size={18} />
                Export Users
              </button>
              <button
                onClick={() => handleExportSessions('csv')}
                className="px-4 py-2 bg-blue-500/20 border border-blue-500/30 text-blue-400 rounded-lg hover:bg-blue-500/30 transition-colors flex items-center gap-2"
                title="Export sessions to CSV"
              >
                <FiDownload size={18} />
                Export Sessions
              </button>
              <button
                onClick={handleRefresh}
                className="px-4 py-2 bg-gray-800 border border-purple-500/30 rounded-lg hover:bg-gray-700 transition-colors flex items-center gap-2"
              >
                <FiRefreshCw size={18} />
                Refresh
              </button>
              <button
                onClick={handlePurgeAllUsers}
                className="px-4 py-2 bg-red-500/20 border border-red-500/50 text-red-400 rounded-lg hover:bg-red-500/30 transition-colors flex items-center gap-2"
              >
                <FiTrash2 size={18} />
                Purge All Data
              </button>
            </div>
          </div>
        </motion.div>

        {/* Summary Cards Grid */}
        <div className="grid grid-cols-12 gap-6 mb-6 rounded-2xl overflow-hidden">
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.1 }}
            className="col-span-12 md:col-span-6 lg:col-span-3 bg-gradient-to-br from-purple-500/20 to-purple-600/10 border border-purple-500/30 rounded-xl p-6"
          >
            <div className="flex items-center justify-between mb-2">
              <FiUsers className="text-purple-400" size={24} />
              <span className="text-xs text-purple-300 font-medium">TOTAL USERS</span>
            </div>
            <p className="text-3xl font-bold text-white">{summary?.total_users || 0}</p>
            <p className="text-sm text-gray-400 mt-1">
              {onlineUsers.size} online now
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.2 }}
            className="col-span-12 md:col-span-6 lg:col-span-3 bg-gradient-to-br from-blue-500/20 to-blue-600/10 border border-blue-500/30 rounded-xl p-6"
          >
            <div className="flex items-center justify-between mb-2">
              <FiActivity className="text-blue-400" size={24} />
              <span className="text-xs text-blue-300 font-medium">TOTAL SESSIONS</span>
            </div>
            <p className="text-3xl font-bold text-white">{summary?.total_sessions || 0}</p>
            <p className="text-sm text-gray-400 mt-1">
              {summary?.pending_sessions || 0} in progress
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.3 }}
            className="col-span-12 md:col-span-6 lg:col-span-3 bg-gradient-to-br from-green-500/20 to-green-600/10 border border-green-500/30 rounded-xl p-6"
          >
            <div className="flex items-center justify-between mb-2">
              <FiCheckCircle className="text-green-400" size={24} />
              <span className="text-xs text-green-300 font-medium">COMPLETED</span>
            </div>
            <p className="text-3xl font-bold text-white">{summary?.completed_sessions || 0}</p>
            <p className="text-sm text-gray-400 mt-1">
              {summary?.success_rate || 0}% success rate
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.4 }}
            className="col-span-12 md:col-span-6 lg:col-span-3 bg-gradient-to-br from-red-500/20 to-red-600/10 border border-red-500/30 rounded-xl p-6"
          >
            <div className="flex items-center justify-between mb-2">
              <FiAlertTriangle className="text-red-400" size={24} />
              <span className="text-xs text-red-300 font-medium">POTENTIAL MITM</span>
            </div>
            <p className="text-3xl font-bold text-white">{mitmStats?.total_failed_validations || 0}</p>
            <p className="text-sm text-gray-400 mt-1">
              Failed validations detected
            </p>
          </motion.div>
        </div>

        {/* Session Trends Chart */}
        {securityInsights?.mitm_trend && securityInsights.mitm_trend.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="grid grid-cols-12 gap-6 mb-6"
          >
            <div className="col-span-12 bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-2xl p-6 overflow-hidden">
              <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                <FiTrendingUp className="text-blue-400" />
                Session Activity Trends (Last 30 Days)
              </h3>
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={securityInsights.mitm_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis 
                    dataKey="date" 
                    stroke="#9CA3AF"
                    tick={{ fill: '#9CA3AF' }}
                  />
                  <YAxis 
                    stroke="#9CA3AF"
                    tick={{ fill: '#9CA3AF' }}
                  />
                  <Tooltip 
                    contentStyle={{
                      backgroundColor: '#1F2937',
                      border: '1px solid #374151',
                      borderRadius: '8px',
                      color: '#fff'
                    }}
                  />
                  <Legend wrapperStyle={{ color: '#9CA3AF' }} />
                  <Area 
                    type="monotone" 
                    dataKey="attacks" 
                    stroke="#EF4444" 
                    fill="#EF444420" 
                    name="Failed Sessions"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </motion.div>
        )}

        {/* Tab Navigation */}
        <div className="flex gap-4 mb-6 border-b border-gray-800">
          <button
            onClick={() => setCurrentTab('users')}
            className={`px-6 py-3 font-medium transition-all ${
              currentTab === 'users'
                ? 'text-purple-400 border-b-2 border-purple-500'
                : 'text-gray-400 hover:text-gray-300'
            }`}
          >
            <FiUsers className="inline mr-2" />
            User Data
          </button>
          <button
            onClick={() => setCurrentTab('sessions')}
            className={`px-6 py-3 font-medium transition-all ${
              currentTab === 'sessions'
                ? 'text-purple-400 border-b-2 border-purple-500'
                : 'text-gray-400 hover:text-gray-300'
            }`}
          >
            <FiActivity className="inline mr-2" />
            Session Data
          </button>
        </div>

        {/* Content */}
        <AnimatePresence mode="wait">
          {currentTab === 'users' ? (
            <motion.div
              key="users"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="space-y-6"
            >
              {/* User Filters */}
              <div className="grid grid-cols-12 gap-6 mb-6">
                <div className="col-span-12 bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-xl p-6 overflow-hidden">
                  <div className="flex flex-col md:flex-row gap-4">
                    <div className="flex-1">
                      <label className="block text-sm font-medium text-gray-400 mb-2">
                        <FiSearch className="inline mr-2" />
                        Search Users
                      </label>
                      <input
                        type="text"
                        value={userSearchQuery}
                        onChange={(e) => setUserSearchQuery(e.target.value)}
                        placeholder="Search by email or ID..."
                        className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                      />
                    </div>
                    <div className="md:w-64">
                      <label className="block text-sm font-medium text-gray-400 mb-2">
                        <FiFilter className="inline mr-2" />
                        Filter & Sort
                      </label>
                      <select
                        value={userFilter}
                        onChange={(e) => setUserFilter(e.target.value)}
                        className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                      >
                        <option value="all">All Users</option>
                        <option value="top_senders">Top Senders (Most Files)</option>
                        <option value="first_account">First Account Created</option>
                        <option value="oldest">Oldest Accounts</option>
                        <option value="newest">Newest Accounts</option>
                      </select>
                    </div>
                  </div>
                </div>
              </div>

              {/* User Table */}
              <div className="grid grid-cols-12 gap-6">
                <div className="col-span-12 bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-xl overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead className="bg-gray-800/50 border-b border-gray-700">
                        <tr>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            User
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Role
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Status
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Sessions Sent
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Last Login
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Created
                          </th>
                          <th className="px-6 py-4 text-right text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Actions
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800">
                      {loadingUsers ? (
                        <tr>
                          <td colSpan="7" className="px-6 py-12 text-center">
                            <FiRefreshCw className="w-8 h-8 text-purple-500 animate-spin mx-auto mb-2" />
                            <p className="text-gray-400">Loading users...</p>
                          </td>
                        </tr>
                      ) : filteredUsers.length === 0 ? (
                        <tr>
                          <td colSpan="7" className="px-6 py-12 text-center text-gray-400">
                            No users found
                          </td>
                        </tr>
                      ) : (
                        filteredUsers.map((user, index) => (
                          <motion.tr
                            key={user.user_id}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: index * 0.05 }}
                            className="hover:bg-gray-800/30 transition-colors"
                          >
                            <td className="px-6 py-4">
                              <div className="flex items-center gap-3">
                                <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center text-sm font-medium">
                                  {(user.name || user.email)?.charAt(0).toUpperCase()}
                                </div>
                                <div>
                                  <p className="text-sm font-medium text-white">{user.name || user.email}</p>
                                  <p className="text-xs text-gray-500">{user.email}</p>
                                </div>
                              </div>
                            </td>
                            <td className="px-6 py-4">
                              {user.role === 'ADMIN' ? (
                                <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-purple-500/20 text-purple-400 border border-purple-500/30">
                                  <FiShield size={12} />
                                  Admin
                                </span>
                              ) : (
                                <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-gray-500/20 text-gray-400 border border-gray-500/30">
                                  <FiUsers size={12} />
                                  User
                                </span>
                              )}
                            </td>
                            <td className="px-6 py-4">
                              {onlineUsers.has(user.id) ? (
                                <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-green-500/20 text-green-400 border border-green-500/30">
                                  <span className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></span>
                                  Online
                                </span>
                              ) : (
                                <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-gray-500/20 text-gray-400 border border-gray-500/30">
                                  <span className="w-2 h-2 bg-gray-400 rounded-full"></span>
                                  Offline
                                </span>
                              )}
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-300">
                              {user.sessions_sent || 0}
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-400">
                              {formatRelativeTime(user.last_login_at)}
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-400">
                              {formatDate(user.created_at)}
                            </td>
                            <td className="px-6 py-4 text-right">
                              {user.role !== 'ADMIN' && (
                                <div className="flex items-center gap-2 justify-end">
                                  <button
                                    onClick={() => handleViewActivity(user.user_id)}
                                    className="p-2 bg-blue-500/20 border border-blue-500/30 rounded-lg text-blue-400 hover:bg-blue-500/30 hover:border-blue-500 transition-all"
                                    title="View activity logs"
                                  >
                                    <FiFileText size={14} />
                                  </button>
                                  {user.is_active ? (
                                    <button
                                      onClick={() => handleSuspendUser(user.user_id)}
                                      className="p-2 bg-orange-500/20 border border-orange-500/30 rounded-lg text-orange-400 hover:bg-orange-500/30 hover:border-orange-500 transition-all"
                                      title="Suspend user"
                                    >
                                      <FiLock size={14} />
                                    </button>
                                  ) : (
                                    <button
                                      onClick={() => handleActivateUser(user.user_id)}
                                      className="p-2 bg-green-500/20 border border-green-500/30 rounded-lg text-green-400 hover:bg-green-500/30 hover:border-green-500 transition-all"
                                      title="Activate user"
                                    >
                                      <FiUserCheck size={14} />
                                    </button>
                                  )}
                                  <button
                                    onClick={() => handleDeleteUser(user.user_id)}
                                    className="p-2 bg-red-500/20 border border-red-500/30 rounded-lg text-red-400 hover:bg-red-500/30 hover:border-red-500 transition-all"
                                    title="Delete user"
                                  >
                                    <FiUserX size={14} />
                                  </button>
                                </div>
                              )}
                            </td>
                          </motion.tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
            </motion.div>
          ) : (
            <motion.div
              key="sessions"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              className="space-y-6"
            >
              {/* MITM Attack Graph */}
              <div className="grid grid-cols-12 gap-6">
                <div className="col-span-12 bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-xl p-6 overflow-hidden">
                  <h3 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
                    <FiShield className="text-red-400" />
                    Potential MITM Attacks & Security Insights
                  </h3>
                  
                  {loadingMitm ? (
                    <div className="py-12 text-center">
                      <FiRefreshCw className="w-8 h-8 text-purple-500 animate-spin mx-auto mb-2" />
                      <p className="text-gray-400">Loading security data...</p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {/* MITM Stats */}
                    <div>
                      <div className="grid grid-cols-2 gap-4 mb-6">
                        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4">
                          <p className="text-sm text-red-300 mb-1">Total Failed Validations</p>
                          <p className="text-3xl font-bold text-red-400">
                            {mitmStats?.total_failed_validations || 0}
                          </p>
                        </div>
                        <div className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-4">
                          <p className="text-sm text-orange-300 mb-1">Sessions Affected</p>
                          <p className="text-3xl font-bold text-orange-400">
                            {mitmStats?.sessions_with_failures || 0}
                          </p>
                        </div>
                      </div>
                      
                      <div className="bg-gray-800/50 rounded-lg p-4">
                        <h4 className="text-sm font-medium text-gray-300 mb-3">Recent MITM Detections</h4>
                        <div className="space-y-2 max-h-48 overflow-y-auto">
                          {mitmStats?.recent_failures?.slice(0, 5).map((failure, idx) => (
                            <div key={idx} className="flex items-center justify-between p-2 bg-red-500/5 border border-red-500/20 rounded">
                              <div>
                                <p className="text-xs text-red-400 font-medium">{failure.failure_type}</p>
                                <p className="text-xs text-gray-500">Session #{failure.session_id}</p>
                              </div>
                              <span className="text-xs text-gray-400">
                                {formatRelativeTime(failure.detected_at)}
                              </span>
                            </div>
                          )) || (
                            <p className="text-sm text-gray-500 text-center py-4">No recent MITM attacks detected</p>
                          )}
                        </div>
                      </div>
                    </div>
                    
                    {/* Chart */}
                    <div>
                      <ResponsiveContainer width="100%" height={250}>
                        <AreaChart data={mitmStats?.timeline || []}>
                          <defs>
                            <linearGradient id="colorMitm" x1="0" y1="0" x2="0" y2="1">
                              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3}/>
                              <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                            </linearGradient>
                          </defs>
                          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                          <XAxis 
                            dataKey="date" 
                            stroke="#9ca3af"
                            style={{ fontSize: '12px' }}
                          />
                          <YAxis 
                            stroke="#9ca3af"
                            style={{ fontSize: '12px' }}
                          />
                          <Tooltip 
                            contentStyle={{ 
                              backgroundColor: '#1f2937', 
                              border: '1px solid #374151',
                              borderRadius: '8px'
                            }}
                          />
                          <Area 
                            type="monotone" 
                            dataKey="attacks" 
                            stroke="#ef4444" 
                            fillOpacity={1} 
                            fill="url(#colorMitm)"
                            name="MITM Attacks"
                          />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}
              </div>
            </div>

              {/* Session Filters */}
              <div className="grid grid-cols-12 gap-6">
                <div className="col-span-12 bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-xl p-6 overflow-hidden">
                  <div className="flex flex-col md:flex-row gap-4">
                    <div className="flex-1">
                      <label className="block text-sm font-medium text-gray-400 mb-2">
                        <FiSearch className="inline mr-2" />
                        Search Sessions
                      </label>
                      <input
                        type="text"
                        value={sessionSearchQuery}
                        onChange={(e) => setSessionSearchQuery(e.target.value)}
                        placeholder="Search by sender, receiver, or ID..."
                        className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                      />
                    </div>
                    <div className="md:w-64">
                      <label className="block text-sm font-medium text-gray-400 mb-2">
                        <FiFilter className="inline mr-2" />
                        Filter by Status
                      </label>
                      <select
                        value={sessionFilter}
                        onChange={(e) => setSessionFilter(e.target.value)}
                        className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                      >
                        <option value="all">All Sessions</option>
                        <option value="in_progress">In Progress / Pending</option>
                        <option value="completed">Successfully Completed</option>
                        <option value="failed">Failed / Expired (Potential MITM)</option>
                      </select>
                    </div>
                  </div>
                </div>
              </div>

              {/* Session Table */}
              <div className="grid grid-cols-12 gap-6">
                <div className="col-span-12 bg-gray-900/80 backdrop-blur-sm border border-gray-800 rounded-xl overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead className="bg-gray-800/50 border-b border-gray-700">
                        <tr>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Session ID
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Sender
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Receiver
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Status
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Files
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Created
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Expires
                          </th>
                          <th className="px-6 py-4 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                            Actions
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800">
                      {loadingSessions ? (
                        <tr>
                          <td colSpan="8" className="px-6 py-12 text-center">
                            <FiRefreshCw className="w-8 h-8 text-purple-500 animate-spin mx-auto mb-2" />
                            <p className="text-gray-400">Loading sessions...</p>
                          </td>
                        </tr>
                      ) : filteredSessions.length === 0 ? (
                        <tr>
                          <td colSpan="8" className="px-6 py-12 text-center text-gray-400">
                            No sessions found
                          </td>
                        </tr>
                      ) : (
                        filteredSessions.map((session, index) => (
                          <motion.tr
                            key={session.session_id}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: index * 0.05 }}
                            className="hover:bg-gray-800/30 transition-colors"
                          >
                            <td className="px-6 py-4">
                              <p className="text-sm font-mono text-purple-400">#{session.session_id}</p>
                            </td>
                            <td className="px-6 py-4">
                              <p className="text-sm text-white">{session.sender_email}</p>
                            </td>
                            <td className="px-6 py-4">
                              <p className="text-sm text-white">{session.receiver_email}</p>
                            </td>
                            <td className="px-6 py-4">
                              {getStatusBadge(session.status)}
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-300">
                              {session.file_count || 0} files
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-400">
                              {formatDate(session.created_at)}
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-400">
                              {formatDate(session.expires_at)}
                            </td>
                            <td className="px-6 py-4">
                              <button
                                onClick={() => handleDeleteSession(session.session_id)}
                                className="p-2 bg-red-500/20 border border-red-500/30 rounded-lg text-red-400 hover:bg-red-500/30 hover:border-red-500 transition-all"
                                title="Delete session"
                              >
                                <FiTrash2 size={16} />
                              </button>
                            </td>
                          </motion.tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
            </motion.div>
          )}
        </AnimatePresence>
        </div>
        {/* End of Unified Dashboard Canvas */}
      </div>

      {/* Custom Purge Confirmation Modal */}
      <AnimatePresence>
        {showPurgeModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 px-4"
            onClick={cancelPurge}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              className="bg-gray-900 border-2 border-red-500/50 rounded-2xl p-8 max-w-2xl w-full shadow-2xl"
            >
              {/* Header */}
              <div className="flex items-center gap-4 mb-6">
                <div className="w-16 h-16 bg-red-500/20 border-2 border-red-500 rounded-full flex items-center justify-center">
                  <FiAlertTriangle className="w-8 h-8 text-red-500" />
                </div>
                <div>
                  <h2 className="text-2xl font-bold text-red-400">EXTREME DANGER</h2>
                  <p className="text-gray-400 text-sm">This action cannot be undone</p>
                </div>
              </div>

              {/* Warning Message */}
              <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-6 mb-6">
                <h3 className="text-lg font-semibold text-white mb-3">You are about to permanently delete:</h3>
                <ul className="space-y-2 text-gray-300">
                  <li className="flex items-center gap-2">
                    <FiXCircle className="text-red-400 flex-shrink-0" />
                    <span><strong>ALL user accounts</strong> (except admin users)</span>
                  </li>
                  <li className="flex items-center gap-2">
                    <FiXCircle className="text-red-400 flex-shrink-0" />
                    <span><strong>ALL sessions and transaction data</strong></span>
                  </li>
                  <li className="flex items-center gap-2">
                    <FiXCircle className="text-red-400 flex-shrink-0" />
                    <span><strong>ALL encrypted files and messages</strong></span>
                  </li>
                  <li className="flex items-center gap-2">
                    <FiXCircle className="text-red-400 flex-shrink-0" />
                    <span><strong>ALL cryptographic keys and signatures</strong></span>
                  </li>
                  <li className="flex items-center gap-2">
                    <FiXCircle className="text-red-400 flex-shrink-0" />
                    <span><strong>ALL audit logs and security records</strong></span>
                  </li>
                </ul>
              </div>

              {/* Confirmation Input */}
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-300 mb-3">
                  To confirm this irreversible action, type <span className="text-red-400 font-bold">DELETE ALL</span> below:
                </label>
                <input
                  type="text"
                  value={purgeConfirmText}
                  onChange={(e) => setPurgeConfirmText(e.target.value)}
                  placeholder="Type DELETE ALL"
                  className="w-full px-4 py-3 bg-gray-800 border-2 border-gray-700 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-red-500 focus:ring-2 focus:ring-red-500/20 font-mono"
                  autoFocus
                />
              </div>

              {/* Action Buttons */}
              <div className="flex gap-4">
                <button
                  onClick={cancelPurge}
                  className="flex-1 px-6 py-3 bg-gray-800 border border-gray-700 text-gray-300 rounded-lg hover:bg-gray-700 transition-all font-medium"
                >
                  Cancel
                </button>
                <button
                  onClick={confirmPurgeAll}
                  disabled={purgeConfirmText !== 'DELETE ALL'}
                  className={`flex-1 px-6 py-3 rounded-lg font-medium transition-all flex items-center justify-center gap-2 ${
                    purgeConfirmText === 'DELETE ALL'
                      ? 'bg-red-500 hover:bg-red-600 text-white border-2 border-red-400'
                      : 'bg-gray-800 text-gray-500 border border-gray-700 cursor-not-allowed'
                  }`}
                >
                  <FiTrash2 size={18} />
                  Confirm Purge All Data
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Activity Logs Modal */}
      <AnimatePresence>
        {showActivityModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 px-4"
            onClick={() => setShowActivityModal(false)}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              className="bg-gray-900 border-2 border-purple-500/50 rounded-2xl p-8 max-w-4xl w-full max-h-[80vh] overflow-y-auto shadow-2xl"
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h2 className="text-3xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
                    User Activity Logs
                  </h2>
                  <p className="text-gray-400 mt-1">User ID: {activityUserId}</p>
                </div>
                <button
                  onClick={() => setShowActivityModal(false)}
                  className="p-2 hover:bg-gray-800 rounded-lg transition-colors"
                >
                  <FiXCircle size={24} className="text-gray-400" />
                </button>
              </div>

              {/* Activity Logs Table */}
              {loadingActivity ? (
                <div className="text-center py-12">
                  <FiRefreshCw className="w-8 h-8 text-purple-500 animate-spin mx-auto mb-4" />
                  <p className="text-gray-400">Loading activity logs...</p>
                </div>
              ) : activityLogs.length === 0 ? (
                <div className="text-center py-12">
                  <FiActivity className="w-16 h-16 text-gray-600 mx-auto mb-4" />
                  <p className="text-gray-400">No activity logs found for this user</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {activityLogs.map((log, index) => (
                    <motion.div
                      key={log.id}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.05 }}
                      className="bg-gray-800/50 border border-gray-700 rounded-lg p-4 hover:bg-gray-800 transition-colors"
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-2">
                            <span className={`px-2 py-1 rounded text-xs font-medium ${
                              log.status === 'SUCCESS' 
                                ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                                : log.status === 'FAILURE'
                                ? 'bg-red-500/20 text-red-400 border border-red-500/30'
                                : 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
                            }`}>
                              {log.status}
                            </span>
                            <span className="text-sm font-medium text-white">{log.action}</span>
                            <span className="text-xs text-gray-500">{log.resource_type}</span>
                          </div>
                          <div className="grid grid-cols-2 gap-2 text-xs text-gray-400">
                            <div>
                              <span className="font-medium">Time:</span> {new Date(log.created_at).toLocaleString()}
                            </div>
                            <div>
                              <span className="font-medium">IP:</span> {log.ip_address || 'N/A'}
                            </div>
                            {log.session_id && (
                              <div className="col-span-2">
                                <span className="font-medium">Session ID:</span> {log.session_id}
                              </div>
                            )}
                            {log.metadata && Object.keys(log.metadata).length > 0 && (
                              <div className="col-span-2">
                                <span className="font-medium">Details:</span> {JSON.stringify(log.metadata)}
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </div>
              )}

              {/* Close Button */}
              <div className="mt-6 flex justify-end">
                <button
                  onClick={() => setShowActivityModal(false)}
                  className="px-6 py-2 bg-gray-800 border border-gray-700 text-gray-300 rounded-lg hover:bg-gray-700 transition-all"
                >
                  Close
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Suspension Modal */}
      <AnimatePresence>
        {showSuspendModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 px-4"
            onClick={() => setShowSuspendModal(false)}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              className="bg-gray-900 border-2 border-orange-500/50 rounded-2xl p-8 max-w-md w-full shadow-2xl"
            >
              {/* Header */}
              <div className="flex items-center gap-3 mb-6">
                <div className="p-3 bg-orange-500/20 border border-orange-500/30 rounded-xl">
                  <FiLock className="text-orange-400" size={24} />
                </div>
                <div>
                  <h2 className="text-2xl font-bold text-white">Suspend User</h2>
                  <p className="text-gray-400 text-sm">Temporarily deactivate this account</p>
                </div>
              </div>

              {/* Warning */}
              <div className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-4 mb-6">
                <p className="text-orange-300 text-sm">
                  ⚠️ <strong>This will:</strong>
                </p>
                <ul className="text-orange-200 text-sm mt-2 ml-4 space-y-1 list-disc">
                  <li>Prevent user from logging in</li>
                  <li>Log them out immediately</li>
                  <li>Record suspension in audit logs</li>
                </ul>
              </div>

              {/* Reason Input */}
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Suspension Reason (Optional)
                </label>
                <textarea
                  value={suspendReason}
                  onChange={(e) => setSuspendReason(e.target.value)}
                  placeholder="e.g., Policy violation, security concern..."
                  className="w-full px-4 py-3 bg-gray-800 border border-gray-700 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-orange-500 resize-none"
                  rows="3"
                />
              </div>

              {/* Actions */}
              <div className="flex gap-3">
                <button
                  onClick={() => setShowSuspendModal(false)}
                  className="flex-1 px-4 py-3 bg-gray-800 border border-gray-700 text-gray-300 rounded-lg hover:bg-gray-700 transition-all font-medium"
                >
                  Cancel
                </button>
                <button
                  onClick={confirmSuspendUser}
                  className="flex-1 px-4 py-3 bg-gradient-to-r from-orange-500 to-red-500 text-white rounded-lg hover:shadow-lg hover:shadow-orange-500/50 transition-all font-medium"
                >
                  Suspend User
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export default AdminDashboard
