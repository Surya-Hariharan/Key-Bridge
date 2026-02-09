import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { FiClock, FiUser, FiMail, FiDownload, FiPause, FiPlay, FiChevronDown, FiChevronUp, FiKey, FiAlertTriangle, FiCopy, FiEye, FiEyeOff, FiTrash2, FiFile, FiMessageSquare } from 'react-icons/fi'
import { sessionAPI } from '../services/api'
import { useAuthStore } from '../store/authStore'
import toast from 'react-hot-toast'
import CountdownTimer from './CountdownTimer'
import ConfirmationModal from './ConfirmationModal'

const SessionCard = ({ session, onUpdate, selectionMode = false }) => {
  const [expanded, setExpanded] = useState(false)
  const [loading, setLoading] = useState(false)
  const [keyShare, setKeyShare] = useState(null)
  const [showKeyShare, setShowKeyShare] = useState(false)
  const [loadingKeyShare, setLoadingKeyShare] = useState(false)
  const [files, setFiles] = useState([])
  const [loadingFiles, setLoadingFiles] = useState(false)
  const [showSuspendModal, setShowSuspendModal] = useState(false)
  const [showDeleteModal, setShowDeleteModal] = useState(false)
  const { user } = useAuthStore()

  const getStatusColor = (status) => {
    switch (status) {
      case 'ACTIVE':
      case 'IN_PROGRESS':
        return 'bg-gradient-to-r from-green-500 to-emerald-500 text-white'
      case 'PENDING':
        return 'bg-gradient-to-r from-yellow-500 to-orange-500 text-white'
      case 'SUSPENDED':
        return 'bg-gradient-to-r from-blue-500 to-cyan-500 text-white'
      case 'COMPLETED':
        return 'bg-gradient-to-r from-purple-500 to-pink-500 text-white'
      case 'EXPIRED':
      case 'FAILED':
        return 'bg-gradient-to-r from-red-500 to-rose-500 text-white'
      default:
        return 'bg-gray-700 text-gray-300'
    }
  }

  const handleSuspend = async () => {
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

  const handleDelete = async () => {
    setLoading(true)
    try {
      await sessionAPI.deleteSession(session.session_id)
      toast.success('Session deleted successfully')
      onUpdate()
    } catch (error) {
      const errorMsg = error.response?.data?.error || 'Failed to delete session'
      toast.error(errorMsg)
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

  const handleComplete = async () => {
    setLoading(true)
    try {
      await sessionAPI.complete(session.session_id)
      toast.success('✅ Session marked as completed!')
      onUpdate()
    } catch (error) {
      const errorMsg = error.response?.data?.error || 'Failed to complete session'
      toast.error(errorMsg)
    } finally {
      setLoading(false)
    }
  }

  const handleDownloadFile = async (file) => {
    // Get key from user or use server approach
    const keyToUse = keyShare?.key_share || prompt('Enter the Shared Secret Key from your email:')
    
    if (!keyToUse) {
      toast.error('Shared secret key is required to download files')
      return
    }

    setLoading(true)
    try {
      // First, request access to the file
      await sessionAPI.accessFile(session.session_id, file.file_id, keyToUse)
      
      // Then download the file
      const response = await sessionAPI.downloadFile(session.session_id, file.file_id)
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', file.filename || 'download')
      document.body.appendChild(link)
      link.click()
      link.remove()
      
      toast.success(`${file.filename} downloaded successfully!`)
      
      // Refresh files to update download count
      fetchFiles()
    } catch (error) {
      const errorMsg = error.response?.data?.error || 'Failed to download file'
      toast.error(errorMsg)
    } finally {
      setLoading(false)
    }
  }

  const fetchFiles = async () => {
    // Always fetch files when expanded, don't skip if files already loaded
    // This ensures we get the latest file list
    if (!expanded) return
    
    setLoadingFiles(true)
    console.log(`🔄 Fetching files for session ${session.session_id}...`)
    
    try {
      const response = await sessionAPI.getFiles(session.session_id)
      const fetchedFiles = response.data.files || []
      setFiles(fetchedFiles)
      console.log(`✅ Fetched ${fetchedFiles.length} files for session ${session.session_id}:`, fetchedFiles)
      
      if (fetchedFiles.length === 0) {
        console.warn(`⚠️  No files found for session ${session.session_id}`)
        console.warn('   Session approach:', session.approach)
        console.warn('   Session status:', session.status)
      }
    } catch (error) {
      console.error('❌ Failed to fetch files:', error)
      console.error('   Error response:', error.response?.data)
      console.error('   Status code:', error.response?.status)
      toast.error('Failed to load files')
    } finally {
      setLoadingFiles(false)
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

  const handleViewKeyShare = async () => {
    if (keyShare) {
      setShowKeyShare(!showKeyShare)
      return
    }

    setLoadingKeyShare(true)
    try {
      const response = await sessionAPI.getKeyShare(session.session_id)
      setKeyShare(response.data)
      setShowKeyShare(true)
      toast.success('Key share retrieved from server (INSECURE!)', {
        icon: '⚠️',
        duration: 5000,
      })
      console.log('Key share retrieved:', response.data)
    } catch (error) {
      const errorMsg = error.response?.data?.error || 'Failed to get key share'
      console.error('Key share error:', error.response?.data || error.message)
      toast.error(errorMsg)
    } finally {
      setLoadingKeyShare(false)
    }
  }

  const handleCopyKeyShare = () => {
    if (keyShare?.key_share) {
      navigator.clipboard.writeText(keyShare.key_share)
      toast.success('Key share copied to clipboard')
    }
  }

  const handleCopySessionId = () => {
    navigator.clipboard.writeText(session.session_id)
    toast.success('Session ID copied to clipboard')
  }

  const handleJoinSession = async () => {
    // Handle FINGERPRINT approach differently - no key share needed
    if (isFingerprintApproach) {
      setLoading(true)
      try {
        // For fingerprint approach, initiate the DH key exchange and verification
        toast.loading('Initiating digital fingerprint verification...', { duration: 2000 })
        
        console.log('🔷 Fingerprint join request:', {
          session_id: session.session_id,
          approach: 'fingerprint',
          endpoint: '/sessions/join'
        })
        
        const response = await sessionAPI.joinSession({
          session_id: session.session_id,
          approach: 'fingerprint'
        })
        
        console.log('✅ Fingerprint join response:', response)
        toast.success('✅ Digital fingerprint verified! Session joined securely.')
        onUpdate()
      } catch (error) {
        console.error('❌ Fingerprint join error:', error)
        console.error('Error details:', {
          message: error.message,
          response: error.response?.data,
          status: error.response?.status,
          config: error.config
        })
        const errorMessage = error.response?.data?.error || error.message || 'Failed to verify digital fingerprint'
        toast.error(`❌ ${errorMessage}`)
      } finally {
        setLoading(false)
      }
      return
    }

    // Handle SERVER and OOB approaches - require key share
    if (!keyShare?.key_share && isServerApproach) {
      toast.error('Please show and copy the key first')
      return
    }

    const keyToUse = keyShare?.key_share || prompt('Enter the Shared Secret Key from your email:')
    
    if (!keyToUse) {
      toast.error('Shared secret key is required to join the session')
      return
    }

    setLoading(true)
    try {
      const response = await sessionAPI.joinSession({
        session_id: session.session_id,
        key_share: keyToUse
      })
      toast.success('Session joined successfully! ✅')
      onUpdate()
    } catch (error) {
      const errorMessage = error.response?.data?.error || 'Failed to join session'
      if (errorMessage.includes('expired')) {
        toast.error('⏰ Session has expired!')
      } else if (errorMessage.includes('invalid')) {
        toast.error('❌ Invalid Session ID or Access Key')
      } else {
        toast.error(errorMessage)
      }
    } finally {
      setLoading(false)
    }
  }

  const isReceiver = session.receiver_id === user?.id || session.receiver_email === user?.email
  const isSender = session.sender_id === user?.id || session.sender_email === user?.email
  const isServerApproach = session.approach === 'server'
  const isFingerprintApproach = session.approach === 'fingerprint'
  const isOOBApproach = session.approach === 'oob'

  // Fetch files when expanded
  useEffect(() => {
    if (expanded) {
      fetchFiles()
    }
  }, [expanded])

  // Enhanced debug logging
  console.log('🔍 SessionCard Debug:', {
    session_id: session.session_id,
    session_status: session.status,
    session_approach: session.approach,
    session_receiver_id: session.receiver_id,
    session_receiver_id_type: typeof session.receiver_id,
    session_receiver_email: session.receiver_email,
    user_id: user?.id,
    user_id_type: typeof user?.id,
    user_email: user?.email,
    isReceiver: isReceiver,
    isReceiver_by_id: session.receiver_id === user?.id,
    isReceiver_by_email: session.receiver_email === user?.email,
    isSender: isSender,
    isServerApproach: isServerApproach,
    shouldShowJoinSection: isReceiver && session.status === 'PENDING',
    shouldShowKeyButton: isReceiver && isServerApproach,
    comparison_result: session.receiver_id === user?.id,
    ids_match_string: String(session.receiver_id) === String(user?.id)
  })

  return (
    <motion.div
      layout
      className="bg-gray-800/40 backdrop-blur-xl border border-purple-500/20 rounded-xl p-4 hover:shadow-lg hover:shadow-purple-500/20 transition-all"
    >
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <div className="flex items-center space-x-3 mb-2 flex-wrap gap-2">
            <h3 className="text-lg font-semibold text-white">
              Session: {session.session_id}
            </h3>
            <span className={`px-3 py-1 rounded-lg text-xs font-semibold shadow-lg ${getStatusColor(session.status)}`}>
              {session.status}
            </span>
            {session.approach && (
              <span className={`px-3 py-1 rounded-lg text-xs font-semibold ${
                session.approach === 'oob' 
                  ? 'bg-green-500/20 text-green-300 border border-green-500/30'
                  : session.approach === 'fingerprint'
                  ? 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
                  : 'bg-red-500/20 text-red-300 border border-red-500/30'
              }`}>
                {session.approach === 'oob' ? '🔒 OOB' : session.approach === 'fingerprint' ? '🔷 Fingerprint' : '⚠️ Server'}
              </span>
            )}
            <CountdownTimer expiresAt={session.expires_at} sessionStatus={session.status} />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            <div className="flex items-center text-gray-300">
              <FiUser className="mr-2" />
              <span>Sender: {session.sender_email || 'N/A'}</span>
            </div>
            <div className="flex items-center text-gray-300">
              <FiMail className="mr-2" />
              <span>Receiver: {session.receiver_email || 'N/A'}</span>
            </div>
            <div className="flex items-center text-gray-300">
              <FiClock className="mr-2" />
              <span>Created: {formatDate(session.created_at)}</span>
            </div>
            {session.expires_at && (
              <div className="flex items-center text-gray-300">
                <FiClock className="mr-2" />
                <span>Expires: {formatDate(session.expires_at)}</span>
              </div>
            )}
          </div>

          {/* Message from Sender - Only visible to receiver */}
          {session.message && session.message.trim() !== '' && isReceiver && (
            <div className="mt-4 p-4 bg-gradient-to-br from-blue-500/10 to-purple-500/10 border-2 border-blue-500/30 rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <FiMessageSquare className="text-blue-400" />
                <span className="font-semibold text-blue-300">Message from Sender</span>
              </div>
              <p className="text-sm text-gray-200 whitespace-pre-wrap">
                {session.message}
              </p>
            </div>
          )}

          {/* Join Session Information - For Receivers */}
          {isReceiver && session.status === 'PENDING' && (
            <div className="mt-4 p-4 bg-gradient-to-br from-purple-500/10 to-pink-500/10 border-2 border-purple-500/40 rounded-lg">
              <div className="flex items-center gap-2 mb-3">
                <FiKey className="text-purple-400 text-xl" />
                <span className="font-bold text-purple-300 text-lg">Join Session Details</span>
              </div>
              
              {/* Session ID - Always visible */}
              <div className="mb-4">
                <label className="text-xs font-semibold text-purple-400 mb-1 block">Session ID</label>
                <div className="flex items-center gap-2">
                  <div className="flex-1 bg-gray-900/70 border border-purple-500/30 rounded-lg p-3">
                    <p className="text-sm text-gray-100 font-mono break-all select-all">
                      {session.session_id}
                    </p>
                  </div>
                  <button
                    onClick={handleCopySessionId}
                    className="p-3 bg-purple-500/20 hover:bg-purple-500/30 rounded-lg text-purple-300 transition-all flex items-center gap-1"
                    title="Copy Session ID"
                  >
                    <FiCopy size={16} />
                  </button>
                </div>
              </div>

              {/* Shared Secret Key - SERVER APPROACH ONLY */}
              {isServerApproach ? (
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-xs font-semibold text-purple-400">Shared Secret Key</label>
                    {!showKeyShare && (
                      <button
                        onClick={handleViewKeyShare}
                        disabled={loadingKeyShare}
                        className="px-3 py-1.5 bg-purple-500/20 border border-purple-500/40 text-purple-300 rounded-lg text-xs font-semibold hover:bg-purple-500/30 transition-all disabled:opacity-50 flex items-center gap-2"
                      >
                        {loadingKeyShare ? 'Loading...' : <><FiEye className="text-xs" /> Show Key</>}
                      </button>
                    )}
                  </div>
                  
                  {showKeyShare && keyShare ? (
                    <motion.div
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="flex items-center gap-2"
                    >
                      <div className="flex-1 bg-gray-900/70 border border-purple-500/30 rounded-lg p-3">
                        <p className="text-sm text-gray-100 font-mono break-all select-all">
                          {keyShare.key_share}
                        </p>
                      </div>
                      <button
                        onClick={handleCopyKeyShare}
                        className="p-3 bg-purple-500/20 hover:bg-purple-500/30 rounded-lg text-purple-300 transition-all flex items-center gap-1"
                        title="Copy Shared Secret"
                      >
                        <FiCopy size={16} />
                      </button>
                    </motion.div>
                  ) : (
                    <div className="bg-gray-900/50 border border-purple-500/20 rounded-lg p-3 text-center">
                      <p className="text-xs text-gray-400">Click "Show Key" to reveal the shared secret</p>
                    </div>
                  )}
                  
                  <p className="text-xs text-orange-300 mt-2 flex items-center gap-1">
                    <FiAlertTriangle size={12} />
                    Server approach - key transmitted via server (less secure)
                  </p>
                </div>
              ) : isFingerprintApproach ? (
                /* FINGERPRINT APPROACH - Digital fingerprint verification */
                <div className="bg-blue-500/10 border-2 border-blue-500/30 rounded-lg p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <FiKey className="text-blue-400" />
                    <span className="font-semibold text-blue-300">Digital Fingerprint Verification</span>
                  </div>
                  <p className="text-sm text-blue-200 mb-2">
                    🔷 This session uses the <strong>Digital Fingerprint</strong> approach - the most secure method.
                  </p>
                  <p className="text-xs text-blue-300 mb-2">
                    🛡️ Your session is protected by cryptographic fingerprinting with Diffie-Hellman key exchange.
                    The encryption key is derived from a shared secret that never leaves your devices.
                  </p>
                  <div className="mt-3 p-2 bg-gray-900/50 border border-blue-500/20 rounded">
                    <p className="text-xs text-gray-400">
                      💡 <strong>Security:</strong> MITM-resistant with real-time verification
                    </p>
                  </div>
                </div>
              ) : (
                /* OOB APPROACH - Key NOT shown, must check email */
                <div className="bg-green-500/10 border-2 border-green-500/30 rounded-lg p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <FiMail className="text-green-400" />
                    <span className="font-semibold text-green-300">Shared Secret Sent via Email</span>
                  </div>
                  <p className="text-sm text-green-200 mb-2">
                    🔒 This session uses the secure <strong>Out-of-Band (OOB)</strong> approach.
                  </p>
                  <p className="text-xs text-green-300">
                    ✉️ Check your email (<strong>{session.receiver_email}</strong>) for the shared secret key.
                    The key was sent separately for enhanced security.
                  </p>
                  <div className="mt-3 p-2 bg-gray-900/50 border border-green-500/20 rounded">
                    <p className="text-xs text-gray-400">
                      💡 <strong>Tip:</strong> Search for "Key-Bridge" or "Secure Files" in your inbox
                    </p>
                  </div>
                </div>
              )}

              {/* Instructions */}
              <div className="mt-4 p-3 bg-gray-900/50 border border-purple-500/20 rounded-lg">
                <p className="text-xs font-semibold text-purple-300 mb-2">📋 Quick Join:</p>
                <p className="text-xs text-gray-300">
                  {isServerApproach 
                    ? '1. Click "Show Key" above to reveal the shared secret\n2. Click the "Join Session" button to join immediately'
                    : isFingerprintApproach
                    ? '1. Click "Join Session" to initiate cryptographic handshake\n2. Digital fingerprint will be verified automatically\n3. No manual key entry required'
                    : '1. Check your email for the shared secret key\n2. Click "Join Session" and enter the key when prompted'
                  }
                </p>
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center space-x-2 ml-4">
          {/* Join Session Button - For Receivers with PENDING status */}
          {isReceiver && session.status === 'PENDING' && (
            <button
              onClick={handleJoinSession}
              disabled={loading}
              className="px-4 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-purple-500/50 transition-all disabled:opacity-50 flex items-center gap-2"
              title="Join this session"
            >
              <FiKey />
              Join Session
            </button>
          )}
          
          {/* Complete Session Button - Only for Receivers with ACTIVE status (after joining) */}
          {isReceiver && session.status === 'ACTIVE' && (
            <button
              onClick={handleComplete}
              disabled={loading}
              className="px-4 py-2 bg-gradient-to-r from-green-500 to-emerald-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-green-500/50 transition-all disabled:opacity-50 flex items-center gap-2"
              title="Mark session as completed"
            >
              <FiPlay />
              Complete Session
            </button>
          )}
          
          {session.status === 'ACTIVE' && (
            <>
              <button
                onClick={handleDownload}
                disabled={loading}
                className="p-2 bg-gray-800/50 border border-gray-700 rounded-lg text-purple-400 hover:bg-gray-700/50 hover:border-purple-500 transition-all disabled:opacity-50"
                title="Download file"
              >
                <FiDownload />
              </button>
              <button
                onClick={() => setShowSuspendModal(true)}
                disabled={loading}
                className="p-2 bg-gray-800/50 border border-gray-700 rounded-lg text-pink-400 hover:bg-gray-700/50 hover:border-pink-500 transition-all disabled:opacity-50"
                title="Suspend session"
              >
                <FiPause />
              </button>
            </>
          )}
          {isSender && !selectionMode && (
            <button
              onClick={() => setShowDeleteModal(true)}
              disabled={loading}
              className="p-2 bg-red-500/20 border border-red-500/30 rounded-lg text-red-400 hover:bg-red-500/30 hover:border-red-500 transition-all disabled:opacity-50"
              title="Delete session"
            >
              <FiTrash2 />
            </button>
          )}
          <button
            onClick={() => setExpanded(!expanded)}
            className="p-2 bg-gray-800/50 border border-gray-700 rounded-lg text-gray-300 hover:bg-gray-700/50 hover:border-purple-500 transition-all"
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
          className="mt-4 pt-4 border-t border-purple-500/30 space-y-3"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
            <div>
              <span className="font-medium text-purple-400">Shared Secret:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.shared_secret || 'Not established'}
              </p>
            </div>
            <div>
              <span className="font-medium text-purple-400">OOB Token:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.oob_token || 'Not available'}
              </p>
            </div>
          </div>

          {session.sender_public_key && (
            <div>
              <span className="font-medium text-purple-400">Sender Public Key:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.sender_public_key}
              </p>
            </div>
          )}

          {session.receiver_public_key && (
            <div>
              <span className="font-medium text-purple-400">Receiver Public Key:</span>
              <p className="text-gray-300 font-mono text-xs mt-1 break-all">
                {session.receiver_public_key}
              </p>
            </div>
          )}

          {/* Server Approach Key Share (INSECURE) - Visible to BOTH sender and receiver */}
          {(isSender || isReceiver) && isServerApproach && (
            <div className="mt-4 p-4 bg-red-500/10 border-2 border-red-500/30 rounded-lg">
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                  <FiAlertTriangle className="text-red-400" />
                  <span className="font-bold text-red-300">
                    Server Approach - Key Available {isSender ? '(You are Sender)' : '(You are Receiver)'}
                  </span>
                </div>
                <button
                  onClick={handleViewKeyShare}
                  disabled={loadingKeyShare}
                  className="px-3 py-1.5 bg-red-500/20 border border-red-500/40 text-red-300 rounded-lg text-sm font-semibold hover:bg-red-500/30 transition-all disabled:opacity-50 flex items-center gap-2"
                >
                  {loadingKeyShare ? (
                    'Loading...'
                  ) : showKeyShare ? (
                    <>
                      <FiEyeOff /> Hide Key
                    </>
                  ) : (
                    <>
                      <FiEye /> View Key
                    </>
                  )}
                </button>
              </div>
              
              <p className="text-xs text-red-200 mb-3">
                ⚠️ This session uses SERVER approach. The encryption key is transmitted through the server, making it vulnerable to Man-in-the-Middle attacks. {isSender ? 'As the sender, you can see the key the server has stored.' : 'As the receiver, you can retrieve the key from the server without OOB verification.'}
              </p>

              {showKeyShare && keyShare && (
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="space-y-3"
                >
                  {/* MITM Demonstration Banner */}
                  <div className="bg-gradient-to-r from-red-500/20 to-orange-500/20 border-2 border-red-500/40 rounded-lg p-3 text-center">
                    <p className="text-sm font-bold text-red-300 mb-1">
                      🚨 MITM VULNERABILITY DEMONSTRATION 🚨
                    </p>
                    <p className="text-xs text-red-200">
                      The server has intercepted and can now see your encryption key!
                    </p>
                  </div>
                  
                  <div className="bg-gray-900/50 border border-red-500/20 rounded-lg p-3">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-semibold text-red-400">🔑 Encryption Key Share</span>
                      <button
                        onClick={handleCopyKeyShare}
                        className="p-1.5 bg-red-500/20 hover:bg-red-500/30 rounded text-red-300 transition-all"
                        title="Copy key share"
                      >
                        <FiCopy size={14} />
                      </button>
                    </div>
                    <p className="text-xs text-gray-300 font-mono break-all bg-gray-800/50 p-2 rounded">
                      {keyShare.key_share}
                    </p>
                  </div>

                  <div className="bg-orange-500/10 border border-orange-500/20 rounded-lg p-3">
                    <p className="text-xs text-orange-200">
                      <strong>⚠️ Security Warning:</strong> {keyShare.warning}
                    </p>
                    <p className="text-xs text-orange-300 mt-2">
                      An attacker with access to the server can intercept this key and decrypt your files. This is for educational demonstration only!
                    </p>
                    
                    {keyShare.mitm_demo && (
                      <div className="mt-3 pt-3 border-t border-orange-500/20">
                        <p className="text-xs font-bold text-red-300 mb-2">
                          {keyShare.mitm_demo.message}
                        </p>
                        <ul className="text-xs text-orange-200 space-y-1 ml-4">
                          {keyShare.mitm_demo.implications.map((implication, idx) => (
                            <li key={idx} className="list-disc">{implication}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </motion.div>
              )}
            </div>
          )}

          {/* Files Section - Show all files in the session */}
          {(isSender || isReceiver) && (
            <div className="mt-4 p-4 bg-gradient-to-br from-blue-500/10 to-cyan-500/10 border-2 border-blue-500/40 rounded-lg">
              <div className="flex items-center gap-2 mb-3">
                <FiFile className="text-blue-400 text-xl" />
                <span className="font-bold text-blue-300 text-lg">
                  Session Files {isSender && '(Your Uploads)'}
                </span>
              </div>
              
              {loadingFiles ? (
                <div className="flex justify-center py-4">
                  <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-blue-500" />
                </div>
              ) : files.length === 0 ? (
                <p className="text-sm text-gray-400 text-center py-4">No files uploaded yet</p>
              ) : (
                <div className="space-y-3">
                  {files.map((file, index) => (
                    <motion.div
                      key={file.file_id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.05 }}
                      className="bg-gray-900/50 border border-blue-500/30 rounded-lg p-4"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-2">
                            <FiFile className="text-blue-400 flex-shrink-0" />
                            <h4 className="text-sm font-semibold text-white truncate" title={file.filename}>
                              {file.filename}
                            </h4>
                          </div>
                          <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-gray-400">
                            <div>Size: {(file.file_size / 1024).toFixed(2)} KB</div>
                            <div>Type: {file.content_type || 'Unknown'}</div>
                            <div>Downloaded: {file.download_count} times</div>
                            <div>
                              {file.max_downloads === -1 
                                ? 'Unlimited downloads' 
                                : `${file.downloads_remaining} downloads left`}
                            </div>
                          </div>
                        </div>
                        
                        {/* Show download button for receivers in ACTIVE state, info for senders */}
                        {isReceiver && session.status === 'ACTIVE' ? (
                          <button
                            onClick={() => handleDownloadFile(file)}
                            disabled={loading || (file.max_downloads !== -1 && file.download_count >= file.max_downloads)}
                            className="px-4 py-2 bg-gradient-to-r from-blue-500 to-cyan-500 text-white rounded-lg font-semibold hover:shadow-lg hover:shadow-blue-500/50 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 whitespace-nowrap"
                            title={file.max_downloads !== -1 && file.download_count >= file.max_downloads ? 'Download limit reached' : 'Download this file'}
                          >
                            <FiDownload />
                            Download
                          </button>
                        ) : isSender ? (
                          <div className="text-xs text-gray-400 text-right">
                            <div>Uploaded to session</div>
                            <div className="text-green-400 font-semibold">✓ Available for receiver</div>
                          </div>
                        ) : (
                          <div className="text-xs text-yellow-400">
                            Join session to download
                          </div>
                        )}
                      </div>
                    </motion.div>
                  ))}
                </div>
              )}
            </div>
          )}
        </motion.div>
      )}

      {/* Confirmation Modals */}
      <ConfirmationModal
        isOpen={showSuspendModal}
        onClose={() => setShowSuspendModal(false)}
        onConfirm={handleSuspend}
        title="Suspend Session"
        message="Are you sure you want to suspend this session?"
        type="warning"
        confirmText="Suspend"
        cancelText="Cancel"
      />

      <ConfirmationModal
        isOpen={showDeleteModal}
        onClose={() => setShowDeleteModal(false)}
        onConfirm={handleDelete}
        title="Delete Session"
        message="Are you sure you want to delete this session? This action cannot be undone."
        type="danger"
        confirmText="Delete"
        cancelText="Cancel"
      />
    </motion.div>
  )
}

export default SessionCard
