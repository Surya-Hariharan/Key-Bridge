import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { FiUser, FiMail, FiShield, FiCalendar, FiLock, FiCheckCircle, FiXCircle, FiClock, FiRefreshCw } from 'react-icons/fi';
import { authAPI, sessionAPI } from '../services/api';
import { useAuthStore } from '../store/authStore';
import toast from 'react-hot-toast';

const Profile = () => {
  const { user, updateUser } = useAuthStore();
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [showPasswordChange, setShowPasswordChange] = useState(false);
  const [showNameChange, setShowNameChange] = useState(false);
  const [passwordData, setPasswordData] = useState({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  });
  const [nameData, setNameData] = useState({ newName: '' });

  useEffect(() => {
    // Fetch latest user profile data from database
    fetchUserProfile();
    // Fetch session history
    fetchUserSessions();
  }, []);

  const fetchUserProfile = async () => {
    try {
      setLoading(true);
      const response = await authAPI.getProfile();
      // Update the auth store with the latest user data from database
      updateUser(response.data.user);
    } catch (error) {
      console.error('Failed to fetch user profile:', error);
      toast.error('Failed to load profile data');
    } finally {
      setLoading(false);
    }
  };

  const fetchUserSessions = async () => {
    try {
      setLoadingSessions(true);
      const response = await sessionAPI.getAll();
      setSessions(response.data.sessions || []);
    } catch (error) {
      console.error('Failed to fetch sessions:', error);
      toast.error('Failed to load session history');
    } finally {
      setLoadingSessions(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    
    if (passwordData.newPassword !== passwordData.confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }

    try {
      await authAPI.changePassword({
        current_password: passwordData.currentPassword,
        new_password: passwordData.newPassword,
      });
      toast.success('Password changed successfully');
      setShowPasswordChange(false);
      setPasswordData({ currentPassword: '', newPassword: '', confirmPassword: '' });
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to change password');
    }
  };

  const handleNameChange = async (e) => {
    e.preventDefault();
    try {
      const response = await authAPI.updateProfile({ name: nameData.newName });
      toast.success('Name updated successfully');
      setShowNameChange(false);
      setNameData({ newName: '' });
      // Refresh user data from database
      await fetchUserProfile();
    } catch (error) {
      toast.error(error.response?.data?.error || error.response?.data?.detail || 'Failed to update name');
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: 'long', 
      day: 'numeric' 
    });
  };

  const getStatusColor = (status) => {
    const colors = {
      active: 'text-green-400',
      completed: 'text-blue-400',
      failed: 'text-red-400',
      expired: 'text-yellow-400',
      suspended: 'text-orange-400',
    };
    return colors[status?.toLowerCase()] || 'text-gray-400';
  };

  const getStatusIcon = (status) => {
    const icons = {
      active: FiClock,
      completed: FiCheckCircle,
      failed: FiXCircle,
      expired: FiXCircle,
      suspended: FiClock,
    };
    const Icon = icons[status?.toLowerCase()] || FiClock;
    return <Icon className={getStatusColor(status)} />;
  };

  const getStatusBarColor = (status) => {
    const colors = {
      active: 'bg-yellow-500',
      completed: 'bg-green-500',
      failed: 'bg-red-500',
      expired: 'bg-red-500',
      suspended: 'bg-orange-500',
    };
    return colors[status?.toLowerCase()] || 'bg-gray-500';
  };

  return (
    <div className="space-y-8 pt-20">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="mb-8"
      >
        <h1 className="text-4xl font-bold text-white mb-2">Profile</h1>
        <p className="text-gray-300">Manage your account and view session history</p>
      </motion.div>

      {/* User Details Card */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl p-8 mb-8"
      >
        <h2 className="text-2xl font-bold text-white mb-6">Account Information</h2>
        
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="flex items-center gap-4 animate-pulse">
                <div className="w-12 h-12 bg-gray-700 rounded-full" />
                <div className="flex-1">
                  <div className="h-4 bg-gray-700 rounded w-20 mb-2" />
                  <div className="h-5 bg-gray-700 rounded w-32" />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center">
                <FiUser className="text-white text-xl" />
              </div>
              <div>
                <p className="text-gray-400 text-sm">Name</p>
                <p className="text-white font-semibold">{user?.name || 'Not set'}</p>
              </div>
            </div>

        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center">
            <FiMail className="text-white text-xl" />
          </div>
          <div>
            <p className="text-gray-400 text-sm">Email</p>
            <p className="text-white font-semibold">{user?.email}</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center">
            <FiShield className="text-white text-xl" />
          </div>
          <div>
            <p className="text-gray-400 text-sm">Role</p>
            <p className="text-white font-semibold capitalize">{user?.role || 'User'}</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center">
            <FiCalendar className="text-white text-xl" />
          </div>
          <div>
            <p className="text-gray-400 text-sm">Account Created</p>
            <p className="text-white font-semibold">
              {user?.created_at ? formatDate(user.created_at) : 'N/A'}
            </p>
          </div>
        </div>
      </div>
        )}


      <div className="mt-6 flex gap-4">
        <button
          onClick={() => setShowNameChange(!showNameChange)}
          className="px-6 py-3 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-blue-500/50 transition-all"
        >
          {showNameChange ? 'Cancel' : 'Change Name'}
        </button>
        <button
          onClick={() => setShowPasswordChange(!showPasswordChange)}
          className="px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-purple-500/50 transition-all"
        >
          {showPasswordChange ? 'Cancel' : 'Change Password'}
        </button>
      </div>
    </motion.div>

    {/* Name Change Form */}
    {showNameChange && (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="bg-gray-900/40 backdrop-blur-xl border border-blue-500/30 rounded-2xl p-8"
      >
        <h2 className="text-2xl font-bold text-white mb-6 flex items-center gap-3">
          <FiUser className="text-blue-400" />
          Change Name
        </h2>
        <form onSubmit={handleNameChange} className="space-y-6">
          <div>
            <label className="block text-gray-300 mb-2">New Name</label>
            <input
              type="text"
              value={nameData.newName}
              onChange={(e) => setNameData({ ...nameData, newName: e.target.value })}
              className="w-full px-4 py-3 bg-gray-800/50 border border-blue-500/30 rounded-lg text-white focus:outline-none focus:border-blue-500 transition-colors"
              placeholder="Enter your new name"
              required
            />
          </div>
          <button
            type="submit"
            className="w-full px-6 py-3 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-blue-500/50 transition-all"
          >
            Update Name
          </button>
        </form>
      </motion.div>
    )}

    {/* Password Change Form */}
    {showPasswordChange && (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl p-8"
      >
        <h2 className="text-2xl font-bold text-white mb-6 flex items-center gap-3">
          <FiLock className="text-purple-400" />
          Change Password
        </h2>
        <form onSubmit={handlePasswordChange} className="space-y-6">
          <div>
            <label className="block text-gray-300 mb-2">Current Password</label>
            <input
              type="password"
              value={passwordData.currentPassword}
              onChange={(e) => setPasswordData({ ...passwordData, currentPassword: e.target.value })}
              className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white focus:outline-none focus:border-purple-500 transition-colors"
              placeholder="Enter current password"
              required
            />
          </div>
          <div>
            <label className="block text-gray-300 mb-2">New Password</label>
            <input
              type="password"
              value={passwordData.newPassword}
              onChange={(e) => setPasswordData({ ...passwordData, newPassword: e.target.value })}
              className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white focus:outline-none focus:border-purple-500 transition-colors"
              placeholder="Enter new password"
              required
            />
          </div>
          <div>
            <label className="block text-gray-300 mb-2">Confirm New Password</label>
            <input
              type="password"
              value={passwordData.confirmPassword}
              onChange={(e) => setPasswordData({ ...passwordData, confirmPassword: e.target.value })}
              className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white focus:outline-none focus:border-purple-500 transition-colors"
              placeholder="Confirm new password"
              required
            />
          </div>
          <button
            type="submit"
            className="w-full px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-medium hover:shadow-lg hover:shadow-purple-500/50 transition-all"
          >
            Update Password
          </button>
        </form>
      </motion.div>
    )}

    {/* Session History Table */}
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl p-8"
    >
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-white flex items-center gap-3">
          <FiClock className="text-purple-400" />
          Session History
        </h2>
        <button
          onClick={fetchUserSessions}
          disabled={loadingSessions}
          className="px-4 py-2 bg-purple-500/20 text-purple-400 border border-purple-500/30 rounded-lg hover:bg-purple-500/30 transition-all font-medium flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <FiRefreshCw className={loadingSessions ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {loadingSessions ? (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-4 border-purple-500 border-t-transparent mx-auto" />
          <p className="text-gray-400 mt-4">Loading session history...</p>
        </div>
      ) : sessions.length === 0 ? (
        <div className="text-center py-12 text-gray-400">
          <FiClock className="mx-auto text-gray-500 mb-4" size={48} />
          <p>No session history available</p>
          <p className="text-sm mt-2">Your file transfer sessions will appear here</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-purple-500/20">
                <th className="text-left py-3 px-4 text-gray-300 font-semibold">S.No</th>
                <th className="text-left py-3 px-4 text-gray-300 font-semibold">Session ID</th>
                <th className="text-left py-3 px-4 text-gray-300 font-semibold">File Name</th>
                <th className="text-left py-3 px-4 text-gray-300 font-semibold">Status</th>
                <th className="text-left py-3 px-4 text-gray-300 font-semibold">Progress</th>
                <th className="text-left py-3 px-4 text-gray-300 font-semibold">Date/Time</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((session, index) => (
                <tr
                  key={session.session_id}
                  className="border-b border-purple-500/10 hover:bg-purple-500/5 transition-colors"
                >
                  <td className="py-3 px-4 text-gray-300">{index + 1}</td>
                  <td className="py-3 px-4 text-gray-300 font-mono text-sm">
                    {session.session_id?.substring(0, 12)}...
                  </td>
                  <td className="py-3 px-4 text-gray-300">
                    {session.file_name || 'document.pdf'}
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-2">
                      {getStatusIcon(session.status)}
                      <span className={getStatusColor(session.status)}>
                        {session.status?.toUpperCase()}
                      </span>
                    </div>
                  </td>
                  <td className="py-3 px-4">
                    <div className="w-full bg-gray-700 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full ${getStatusBarColor(session.status)}`}
                        style={{
                          width:
                            session.status === 'completed'
                              ? '100%'
                              : session.status === 'active'
                              ? '50%'
                              : '0%',
                        }}
                      />
                    </div>
                  </td>
                  <td className="py-3 px-4 text-gray-300 text-sm">
                    {formatDate(session.created_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </motion.div>
  </div>
  );
};

export default Profile;
