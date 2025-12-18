import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { FiUsers, FiShield, FiTrash2, FiAlertTriangle } from 'react-icons/fi'
import { adminAPI } from '../services/api'
import toast from 'react-hot-toast'

const AdminPanel = () => {
  const [users, setUsers] = useState([])
  const [statistics, setStatistics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('users')

  useEffect(() => {
    fetchData()
  }, [activeTab])

  const fetchData = async () => {
    setLoading(true)
    try {
      if (activeTab === 'users') {
        const response = await adminAPI.getUsers()
        setUsers(response.data.users || [])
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

  const tabs = [
    { id: 'users', label: 'Users', icon: FiUsers },
    { id: 'mitm', label: 'MITM Statistics', icon: FiShield },
    { id: 'cleanup', label: 'Cleanup', icon: FiTrash2 },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center">
          <FiShield className="mr-3 text-primary-500" />
          Admin Panel
        </h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">
          System administration and management
        </p>
      </div>

      {/* Tabs */}
      <div className="flex space-x-2 border-b border-gray-200 dark:border-gray-700">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center px-6 py-3 font-medium transition-all ${
              activeTab === tab.id
                ? 'text-primary-600 dark:text-primary-400 border-b-2 border-primary-600'
                : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
            }`}
          >
            <tab.icon className="mr-2" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="card">
        {loading ? (
          <div className="flex justify-center py-12">
            <div className="spinner" />
          </div>
        ) : (
          <>
            {/* Users tab */}
            {activeTab === 'users' && (
              <div>
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">
                  All Users ({users.length})
                </h2>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-gray-50 dark:bg-gray-700">
                      <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Email
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Role
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Status
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Created
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                      {users.map((user) => (
                        <motion.tr
                          key={user.user_id}
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          className="hover:bg-gray-50 dark:hover:bg-gray-700"
                        >
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-100">
                            {user.email}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <span className={`badge ${
                              user.role === 'ADMIN' ? 'badge-danger' : 'badge-info'
                            }`}>
                              {user.role}
                            </span>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <span className={`badge ${
                              user.is_active ? 'badge-success' : 'badge-warning'
                            }`}>
                              {user.is_active ? 'Active' : 'Inactive'}
                            </span>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                            {new Date(user.created_at).toLocaleDateString()}
                          </td>
                        </motion.tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* MITM Statistics tab */}
            {activeTab === 'mitm' && (
              <div>
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">
                  MITM Attack Statistics
                </h2>
                {statistics ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    <div className="p-6 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-200 dark:border-red-800">
                      <FiAlertTriangle className="text-red-600 dark:text-red-400 mb-2" size={32} />
                      <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Total Incidents</p>
                      <p className="text-3xl font-bold text-gray-900 dark:text-white">
                        {statistics.total_incidents || 0}
                      </p>
                    </div>
                    <div className="p-6 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg border border-yellow-200 dark:border-yellow-800">
                      <FiShield className="text-yellow-600 dark:text-yellow-400 mb-2" size={32} />
                      <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Blocked Attacks</p>
                      <p className="text-3xl font-bold text-gray-900 dark:text-white">
                        {statistics.blocked_attacks || 0}
                      </p>
                    </div>
                    <div className="p-6 bg-green-50 dark:bg-green-900/20 rounded-lg border border-green-200 dark:border-green-800">
                      <FiUsers className="text-green-600 dark:text-green-400 mb-2" size={32} />
                      <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Protected Users</p>
                      <p className="text-3xl font-bold text-gray-900 dark:text-white">
                        {statistics.protected_users || 0}
                      </p>
                    </div>
                  </div>
                ) : (
                  <p className="text-gray-600 dark:text-gray-400">No statistics available</p>
                )}
              </div>
            )}

            {/* Cleanup tab */}
            {activeTab === 'cleanup' && (
              <div>
                <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">
                  System Cleanup
                </h2>
                <div className="space-y-4">
                  <div className="p-6 border border-gray-200 dark:border-gray-700 rounded-lg hover:border-primary-500 dark:hover:border-primary-400 transition-colors">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                          Expired Sessions
                        </h3>
                        <p className="text-gray-600 dark:text-gray-400">
                          Remove all expired sessions from the database
                        </p>
                      </div>
                      <button
                        onClick={() => handleCleanup('expired_sessions')}
                        className="btn btn-danger"
                      >
                        <FiTrash2 className="mr-2" />
                        Clean Up
                      </button>
                    </div>
                  </div>

                  <div className="p-6 border border-gray-200 dark:border-gray-700 rounded-lg hover:border-primary-500 dark:hover:border-primary-400 transition-colors">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                          Orphaned Files
                        </h3>
                        <p className="text-gray-600 dark:text-gray-400">
                          Remove files not associated with any active session
                        </p>
                      </div>
                      <button
                        onClick={() => handleCleanup('orphaned_files')}
                        className="btn btn-danger"
                      >
                        <FiTrash2 className="mr-2" />
                        Clean Up
                      </button>
                    </div>
                  </div>

                  <div className="p-6 border border-gray-200 dark:border-gray-700 rounded-lg hover:border-primary-500 dark:hover:border-primary-400 transition-colors">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                          Full Cleanup
                        </h3>
                        <p className="text-gray-600 dark:text-gray-400">
                          Perform complete system cleanup (all expired data)
                        </p>
                      </div>
                      <button
                        onClick={() => handleCleanup('full_cleanup')}
                        className="btn btn-danger"
                      >
                        <FiTrash2 className="mr-2" />
                        Full Cleanup
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default AdminPanel
