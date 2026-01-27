import { FiX, FiMail, FiAlertTriangle, FiShield, FiLock, FiUnlock } from 'react-icons/fi'
import { useEffect, useCallback, memo } from 'react'

const KeyExchangeMethodModal = memo(({ onClose, onSelectMethod, receiverEmail }) => {
  // Prevent body scroll when modal is open
  useEffect(() => {
    const body = document.body
    const html = document.documentElement
    
    body.style.overflow = 'hidden'
    body.style.margin = '0'
    body.style.padding = '0'
    html.style.overflow = 'hidden'
    
    return () => {
      body.style.overflow = ''
      body.style.margin = ''
      body.style.padding = ''
      html.style.overflow = ''
    }
  }, [])

  const handleSelectSecure = useCallback(() => {
    onSelectMethod(true) // send_via_email = true
    onClose()
  }, [onSelectMethod, onClose])

  const handleSelectInsecure = useCallback(() => {
    onSelectMethod(false) // send_via_email = false
    onClose()
  }, [onSelectMethod, onClose])

  return (
    <div 
      className="fixed top-0 left-0 right-0 bottom-0 bg-gray-900/80 z-[100] flex items-center justify-center p-4" 
      onClick={onClose}
      style={{ 
        margin: 0,
        position: 'fixed',
        top: 0,
        left: 0,
        width: '100vw',
        height: '100vh'
      }}
    >
      <div
        className="bg-gray-800/90 border border-purple-500/30 rounded-xl shadow-2xl w-full max-w-xl max-h-[85vh] flex flex-col overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b border-purple-500/20">
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2">
                <FiShield className="text-purple-400" />
                Choose Key Exchange Method
              </h2>
              <p className="text-xs text-gray-400 mt-1">
                Select how to send the encryption key to <span className="text-purple-300 font-medium">{receiverEmail}</span>
              </p>
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-purple-400 hover:bg-purple-500/10 rounded-lg p-1 transition-colors"
            >
              <FiX size={20} />
            </button>
          </div>

          {/* Content */}
          <div className="p-4 space-y-3 overflow-y-auto flex-1">
            {/* Educational Banner */}
            <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-3">
              <p className="text-xs text-blue-200">
                <strong>🎓 Educational Purpose:</strong> This feature demonstrates the difference between secure and insecure key exchange methods. 
                Choose the insecure option to see how MITM (Man-in-the-Middle) attacks become possible when keys are not sent through a separate secure channel.
              </p>
            </div>

            {/* Options Grid */}
            <div className="grid md:grid-cols-2 gap-3">
              {/* Secure Option */}
              <button
                onClick={handleSelectSecure}
                className="text-left p-3 bg-gradient-to-br from-green-500/20 to-emerald-500/20 border-2 border-green-500/40 rounded-xl hover:border-green-400/60 hover:scale-[1.01] active:scale-[0.99] transition-all duration-150 group"
              >
                <div className="flex items-start justify-between mb-2">
                  <div className="p-1.5 bg-green-500/20 rounded-lg">
                    <FiMail className="text-green-400 text-lg" />
                  </div>
                  <div className="px-2 py-0.5 bg-green-500/30 text-green-300 text-[10px] font-bold rounded-full">
                    RECOMMENDED
                  </div>
                </div>

                <h3 className="text-base font-bold text-white mb-1.5 flex items-center gap-2">
                  <FiLock className="text-green-400 text-sm" />
                  Out-of-Band (OOB) Approach
                </h3>
                
                <p className="text-xs text-gray-300 mb-3">
                  The encryption key will be sent securely via email to the receiver's registered address
                </p>

                <div className="space-y-1.5">
                  <div className="flex items-start gap-1.5">
                    <span className="text-green-400 text-xs mt-0.5">✓</span>
                    <span className="text-xs text-gray-300">
                      <strong>MITM-Resistant:</strong> Attacker must compromise both application AND email
                    </span>
                  </div>
                  <div className="flex items-start gap-1.5">
                    <span className="text-green-400 text-xs mt-0.5">✓</span>
                    <span className="text-xs text-gray-300">
                      <strong>Secure:</strong> Uses separate communication channel
                    </span>
                  </div>
                  <div className="flex items-start gap-1.5">
                    <span className="text-green-400 text-xs mt-0.5">✓</span>
                    <span className="text-xs text-gray-300">
                      <strong>Verified:</strong> Receiver must be registered in the system
                    </span>
                  </div>
                  <div className="flex items-start gap-1.5">
                    <span className="text-green-400 text-xs mt-0.5">✓</span>
                    <span className="text-xs text-gray-300">
                      <strong>Auditable:</strong> Email trail for security review
                    </span>
                  </div>
                </div>

                <div className="mt-3 pt-3 border-t border-green-500/20">
                  <p className="text-xs text-green-300 font-medium">
                    Security Level: <span className="text-green-400 font-bold">HIGH</span>
                  </p>
                </div>
              </button>

              {/* Insecure Option */}
              <button
                onClick={handleSelectInsecure}
                className="text-left p-3 bg-gradient-to-br from-red-500/20 to-orange-500/20 border-2 border-red-500/40 rounded-xl hover:border-red-400/60 hover:scale-[1.01] active:scale-[0.99] transition-all duration-150 group"
              >
                <div className="flex items-start justify-between mb-2">
                  <div className="p-1.5 bg-red-500/20 rounded-lg">
                    <FiAlertTriangle className="text-red-400 text-lg" />
                  </div>
                  <div className="px-2 py-0.5 bg-orange-500/30 text-orange-300 text-[10px] font-bold rounded-full">
                    FOR DEMO
                  </div>
                </div>

                <h3 className="text-base font-bold text-white mb-1.5 flex items-center gap-2">
                  <FiUnlock className="text-red-400 text-sm" />
                  Server Approach
                </h3>
                
                <p className="text-xs text-gray-300 mb-3">
                  The encryption key will be sent directly through the application server (insecure)
                </p>

                <div className="space-y-1.5">
                  <div className="flex items-start gap-1.5">
                    <span className="text-red-400 text-xs mt-0.5">⚠</span>
                    <span className="text-xs text-gray-300">
                      <strong>MITM-Vulnerable:</strong> Attacker can intercept and replace the key
                    </span>
                  </div>
                  <div className="flex items-start gap-1.5">
                    <span className="text-red-400 text-xs mt-0.5">⚠</span>
                    <span className="text-xs text-gray-300">
                      <strong>Single Channel:</strong> No separate verification path
                    </span>
                  </div>
                  <div className="flex items-start gap-1.5">
                    <span className="text-red-400 text-xs mt-0.5">⚠</span>
                    <span className="text-xs text-gray-300">
                      <strong>No Validation:</strong> Receiver doesn't need to be registered
                    </span>
                  </div>
                  <div className="flex items-start gap-1.5">
                    <span className="text-orange-400 text-xs mt-0.5">ℹ</span>
                    <span className="text-xs text-gray-300">
                      <strong>Educational:</strong> Use for MITM attack demonstrations
                    </span>
                  </div>
                </div>

                <div className="mt-3 pt-3 border-t border-red-500/20">
                  <p className="text-xs text-red-300 font-medium">
                    Security Level: <span className="text-red-400 font-bold">LOW (INSECURE)</span>
                  </p>
                </div>
              </button>
            </div>

            {/* Security Explanation */}
            <div className="bg-purple-500/10 border border-purple-500/30 rounded-lg p-3">
              <h4 className="text-xs font-bold text-purple-300 mb-1.5">🔍 Understanding the Difference</h4>
              <div className="text-xs text-gray-300 space-y-1">
                <p>
                  <strong>OOB Approach (Secure):</strong> An attacker would need to compromise BOTH your application session AND the receiver's email account to perform a MITM attack. This significantly increases security.
                </p>
                <p className="mt-1.5">
                  <strong>Server Approach (Insecure):</strong> An attacker positioned in the network can intercept and replace the encryption key, establishing separate encrypted connections with both parties without detection.
                </p>
              </div>
            </div>

            {/* Action Info */}
            <div className="text-center text-xs text-gray-400">
              Click on either option to proceed with your choice
            </div>
          </div>
        </div>
      </div>
  )
})

KeyExchangeMethodModal.displayName = 'KeyExchangeMethodModal'

export default KeyExchangeMethodModal
