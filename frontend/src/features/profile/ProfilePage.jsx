import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { FiUser, FiMail, FiShield, FiCalendar, FiLock, FiCheckCircle, FiXCircle, FiClock, FiRefreshCw, FiCamera, FiTrash2, FiUpload, FiFile } from 'react-icons/fi';
import { authAPI } from '../../api/accounts.js'
import { transferAPI } from '../../api/transfers.js'
import { useAuthStore } from '../auth/auth-store.js';
import toast from 'react-hot-toast';
import UserAvatar from '../../shared/ui/UserAvatar.jsx';

// Utility function to format role for display
const formatRole = (role) => {
  if (!role) return 'User';
  if (role === 'NORMAL_USER' || role === 'normal_user') return 'User';
  if (role === 'ADMIN') return 'Admin';
  return role;
};

// Utility function to get file type from extension
const getFileType = (filename) => {
  if (!filename) return 'Unknown';
  const ext = filename.split('.').pop().toLowerCase();
  const typeMap = {
    'pdf': 'PDF',
    'doc': 'Word',
    'docx': 'Word',
    'txt': 'Text',
    'csv': 'CSV',
    'xls': 'Excel',
    'xlsx': 'Excel',
    'ppt': 'PowerPoint',
    'pptx': 'PowerPoint',
    'jpg': 'Image',
    'jpeg': 'Image',
    'png': 'Image',
    'gif': 'Image',
    'zip': 'Archive',
    'rar': 'Archive',
    '7z': 'Archive',
    'mp4': 'Video',
    'avi': 'Video',
    'mov': 'Video',
    'mp3': 'Audio',
    'wav': 'Audio'
  };
  return typeMap[ext] || 'File';
};

// Utility function to get filename without extension
const getFileNameWithoutExtension = (filename) => {
  if (!filename) return 'Unknown';
  const lastDotIndex = filename.lastIndexOf('.');
  return lastDotIndex > 0 ? filename.substring(0, lastDotIndex) : filename;
};

const ProfilePage = () => {
  const { user, updateUser } = useAuthStore();
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [uploadingPicture, setUploadingPicture] = useState(false);
  const [showPasswordChange, setShowPasswordChange] = useState(false);
  const [showProfileEdit, setShowProfileEdit] = useState(false);
  const [passwordData, setPasswordData] = useState({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  });
  const [profileData, setProfileData] = useState({
    firstName: '',
    lastName: '',
    name: ''
  });
  const fileInputRef = useRef(null);

  useEffect(() => {
    fetchUserProfile();
    fetchUserSessions();
  }, []);

  useEffect(() => {
    // Update profile form when user data changes
    if (user) {
      setProfileData({
        firstName: user.first_name || '',
        lastName: user.last_name || '',
        name: user.name || ''
      });
    }
  }, [user]);

  const fetchUserProfile = async () => {
    try {
      setLoading(true);
      const response = await authAPI.getProfile();
      updateUser(response.data.user);
    } catch (error) {
      console.error('Failed to fetch user profile:', error.response?.status ?? 'network error');
      toast.error('Failed to load profile data');
    } finally {
      setLoading(false);
    }
  };

  // Fetch user sessions
  const fetchUserSessions = async () => {
    try {
      setLoadingSessions(true);
      const response = await transferAPI.getAll();
      setSessions(response.data.sessions || []);
    } catch (error) {
      console.error('Failed to fetch sessions:', error.response?.status ?? 'network error');
      toast.error('Failed to load session history');
    } finally {
      setLoadingSessions(false);
    }
  };

  const handleFileSelect = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    const allowedTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/gif', 'image/webp'];
    if (!allowedTypes.includes(file.type)) {
      toast.error('Please select a valid image file (PNG, JPG, GIF, or WebP)');
      return;
    }

    // Validate file size (5MB)
    if (file.size > 5 * 1024 * 1024) {
      toast.error('File size must be less than 5MB');
      return;
    }

    try {
      setUploadingPicture(true);
      const response = await authAPI.uploadProfilePicture(file);
      updateUser(response.data.user);
      toast.success('Profile picture updated successfully!');
    } catch (error) {
      toast.error(error.response?.data?.error || 'Failed to upload profile picture');
    } finally {
      setUploadingPicture(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleDeletePicture = async () => {
    if (!confirm('Are you sure you want to remove your profile picture?')) return;

    try {
      setUploadingPicture(true);
      const response = await authAPI.deleteProfilePicture();
      updateUser(response.data.user);
      toast.success('Profile picture removed');
    } catch (error) {
      toast.error('Failed to delete profile picture');
    } finally {
      setUploadingPicture(false);
    }
  };

  const handleProfileUpdate = async (e) => {
    e.preventDefault();
    try {
      const response = await authAPI.updateProfile({
        first_name: profileData.firstName,
        last_name: profileData.lastName,
        name: profileData.name
      });
      updateUser(response.data.user);
      toast.success('Profile updated successfully');
      setShowProfileEdit(false);
    } catch (error) {
      toast.error(error.response?.data?.error || 'Failed to update profile');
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

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: 'long', 
      day: 'numeric' 
    });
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

      {/* Profile Picture Section */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.05 }}
        className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl p-8"
      >
        <h2 className="text-2xl font-bold text-white mb-6 flex items-center gap-3">
          <FiCamera className="text-purple-400" />
          Profile Picture
        </h2>
        
        <div className="flex flex-col md:flex-row items-center gap-8">
          {/* Avatar Display */}
          <div className="relative">
            <UserAvatar user={user} size="xl" clickable={false} />
            {uploadingPicture && (
              <div className="absolute inset-0 bg-black/60 rounded-full flex items-center justify-center">
                <FiRefreshCw className="animate-spin text-white text-2xl" />
              </div>
            )}
          </div>

          {/* Upload Controls */}
          <div className="flex-1 space-y-4">
            <div>
              <h3 className="text-lg font-semibold text-white mb-2">
                {user?.first_name && user?.last_name 
                  ? `${user.first_name} ${user.last_name}` 
                  : user?.name || user?.email}
              </h3>
              <p className="text-sm text-gray-400">
                {user?.profile_picture_url 
                  ? 'Click below to change your profile picture' 
                  : 'Upload a profile picture or use your initials avatar'}
              </p>
            </div>

            <div className="flex flex-wrap gap-3">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg,image/jpg,image/gif,image/webp"
                onChange={handleFileSelect}
                className="hidden"
              />
              
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={uploadingPicture}
                className="px-4 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:from-purple-600 hover:to-pink-600 transition-all flex items-center gap-2 disabled:opacity-50"
              >
                <FiUpload />
                {user?.profile_picture_url ? 'Change Picture' : 'Upload Picture'}
              </button>

              {user?.profile_picture_url && (
                <button
                  onClick={handleDeletePicture}
                  disabled={uploadingPicture}
                  className="px-4 py-2 bg-red-500/20 border border-red-500/40 text-red-300 rounded-lg font-semibold hover:bg-red-500/30 transition-all flex items-center gap-2 disabled:opacity-50"
                >
                  <FiTrash2 />
                  Remove Picture
                </button>
              )}
            </div>

            <p className="text-xs text-gray-500">
              Supported formats: PNG, JPG, GIF, WebP • Max size: 5MB
            </p>
          </div>
        </div>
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
                <p className="text-gray-400 text-sm">Full Name</p>
                <p className="text-white font-semibold">
                  {user?.first_name && user?.last_name 
                    ? `${user.first_name} ${user.last_name}` 
                    : user?.name || 'Not set'}
                </p>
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
                <p className="text-white font-semibold">{formatRole(user?.role)}</p>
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
            onClick={() => setShowProfileEdit(!showProfileEdit)}
            className="px-4 py-2 bg-purple-500/20 border border-purple-500/40 text-purple-300 rounded-lg font-semibold hover:bg-purple-500/30 transition-all flex items-center gap-2"
          >
            <FiUser />
            {showProfileEdit ? 'Cancel Edit' : 'Edit Profile'}
          </button>
          
          <button
            onClick={() => setShowPasswordChange(!showPasswordChange)}
            className="px-4 py-2 bg-pink-500/20 border border-pink-500/40 text-pink-300 rounded-lg font-semibold hover:bg-pink-500/30 transition-all flex items-center gap-2"
          >
            <FiLock />
            Change Password
          </button>
        </div>
      </motion.div>

      {/* Edit Profile Form */}
      {showProfileEdit && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl p-8"
        >
          <h2 className="text-2xl font-bold text-white mb-6 flex items-center gap-3">
            <FiUser className="text-purple-400" />
            Edit Profile
          </h2>
          <form onSubmit={handleProfileUpdate} className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-gray-300 mb-2">First Name</label>
                <input
                  type="text"
                  value={profileData.firstName}
                  onChange={(e) => setProfileData({ ...profileData, firstName: e.target.value })}
                  className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white focus:outline-none focus:border-purple-500 transition-colors"
                  placeholder="Enter your first name"
                />
              </div>
              <div>
                <label className="block text-gray-300 mb-2">Last Name</label>
                <input
                  type="text"
                  value={profileData.lastName}
                  onChange={(e) => setProfileData({ ...profileData, lastName: e.target.value })}
                  className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white focus:outline-none focus:border-purple-500 transition-colors"
                  placeholder="Enter your last name"
                />
              </div>
            </div>
            <div>
              <label className="block text-gray-300 mb-2">Display Name (Optional)</label>
              <input
                type="text"
                value={profileData.name}
                onChange={(e) => setProfileData({ ...profileData, name: e.target.value })}
                className="w-full px-4 py-3 bg-gray-800/50 border border-purple-500/30 rounded-lg text-white focus:outline-none focus:border-purple-500 transition-colors"
                placeholder="Enter a display name"
              />
            </div>
            <button
              type="submit"
              className="px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:from-purple-600 hover:to-pink-600 transition-all"
            >
              Save Changes
            </button>
          </form>
        </motion.div>
      )}

      {/* Change Password Form */}
      {showPasswordChange && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="bg-gray-900/40 backdrop-blur-xl border border-pink-500/30 rounded-2xl p-8"
        >
          <h2 className="text-2xl font-bold text-white mb-6 flex items-center gap-3">
            <FiLock className="text-pink-400" />
            Change Password
          </h2>
          <form onSubmit={handlePasswordChange} className="space-y-6">
            <div>
              <label className="block text-gray-300 mb-2">Current Password</label>
              <input
                type="password"
                value={passwordData.currentPassword}
                onChange={(e) => setPasswordData({ ...passwordData, currentPassword: e.target.value })}
                className="w-full px-4 py-3 bg-gray-800/50 border border-pink-500/30 rounded-lg text-white focus:outline-none focus:border-pink-500 transition-colors"
                required
              />
            </div>
            <div>
              <label className="block text-gray-300 mb-2">New Password</label>
              <input
                type="password"
                value={passwordData.newPassword}
                onChange={(e) => setPasswordData({ ...passwordData, newPassword: e.target.value })}
                className="w-full px-4 py-3 bg-gray-800/50 border border-pink-500/30 rounded-lg text-white focus:outline-none focus:border-pink-500 transition-colors"
                required
              />
            </div>
            <div>
              <label className="block text-gray-300 mb-2">Confirm New Password</label>
              <input
                type="password"
                value={passwordData.confirmPassword}
                onChange={(e) => setPasswordData({ ...passwordData, confirmPassword: e.target.value })}
                className="w-full px-4 py-3 bg-gray-800/50 border border-pink-500/30 rounded-lg text-white focus:outline-none focus:border-pink-500 transition-colors"
                required
              />
            </div>
            <button
              type="submit"
              className="px-6 py-3 bg-gradient-to-r from-pink-500 to-rose-500 text-white rounded-lg font-semibold hover:from-pink-600 hover:to-rose-600 transition-all"
            >
              Change Password
            </button>
          </form>
        </motion.div>
      )}

      {/* Session History */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15 }}
        className="bg-gray-900/40 backdrop-blur-xl border border-purple-500/30 rounded-2xl p-8"
      >
        <h2 className="text-2xl font-bold text-white mb-6">Session History</h2>
        
        {loadingSessions ? (
          <div className="text-center py-8">
            <FiRefreshCw className="animate-spin text-purple-400 text-3xl mx-auto mb-4" />
            <p className="text-gray-400">Loading sessions...</p>
          </div>
        ) : sessions.length === 0 ? (
          <div className="text-center py-12">
            <FiClock className="text-gray-600 text-5xl mx-auto mb-4" />
            <p className="text-gray-400 text-lg">No session history yet</p>
            <p className="text-gray-500 text-sm mt-2">Your file transfer sessions will appear here</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-700">
                  <th className="text-left py-3 px-4 text-gray-400 font-semibold">File Name</th>
                  <th className="text-left py-3 px-4 text-gray-400 font-semibold">File Type</th>
                  <th className="text-left py-3 px-4 text-gray-400 font-semibold">Date</th>
                  <th className="text-left py-3 px-4 text-gray-400 font-semibold">Status</th>
                </tr>
              </thead>
              <tbody>
                {sessions.slice(0, 10).map((session, index) => (
                  <tr
                    key={index}
                    className="border-b border-gray-800 hover:bg-gray-800/40 transition-colors"
                  >
                    <td className="py-4 px-4">
                      <div className="flex items-center gap-3">
                        <FiFile className="text-purple-400 flex-shrink-0" />
                        <div className="max-w-xs overflow-x-auto scrollbar-thin scrollbar-thumb-gray-600 scrollbar-track-transparent">
                          <p className="text-white font-medium whitespace-nowrap">
                            {getFileNameWithoutExtension(session.file_name) || `Session ${session.session_id?.slice(0, 8)}`}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="py-4 px-4">
                      <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-blue-500/20 text-blue-400">
                        {getFileType(session.file_name)}
                      </span>
                    </td>
                    <td className="py-4 px-4">
                      <p className="text-gray-400 text-sm">
                        {formatDate(session.created_at)}
                      </p>
                    </td>
                    <td className="py-4 px-4">
                      <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold ${
                        session.status === 'ACTIVE' ? 'bg-green-500/20 text-green-400' :
                        session.status === 'COMPLETED' ? 'bg-blue-500/20 text-blue-400' :
                        session.status === 'EXPIRED' ? 'bg-yellow-500/20 text-yellow-400' :
                        'bg-gray-500/20 text-gray-400'
                      }`}>
                        {session.status}
                      </span>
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

export default ProfilePage;
