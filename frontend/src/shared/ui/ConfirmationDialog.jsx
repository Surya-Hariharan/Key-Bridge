import { motion, AnimatePresence } from 'framer-motion'
import { FiAlertTriangle, FiTrash2, FiPause } from 'react-icons/fi'

const ConfirmationDialog = ({ isOpen, onClose, onConfirm, title, message, type = 'danger', confirmText = 'OK', cancelText = 'Cancel' }) => {
  if (!isOpen) return null

  const getIcon = () => {
    switch (type) {
      case 'danger':
        return <FiTrash2 className="text-3xl text-red-400" />
      case 'warning':
        return <FiPause className="text-3xl text-yellow-400" />
      default:
        return <FiAlertTriangle className="text-3xl text-purple-400" />
    }
  }

  const getButtonColor = () => {
    switch (type) {
      case 'danger':
        return 'from-red-500 to-rose-500 hover:from-red-600 hover:to-rose-600'
      case 'warning':
        return 'from-yellow-500 to-orange-500 hover:from-yellow-600 hover:to-orange-600'
      default:
        return 'from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600'
    }
  }

  return (
    <AnimatePresence>
      {isOpen && (
        <div 
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          onClick={onClose}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: 20 }}
            transition={{ duration: 0.2 }}
            className="bg-gradient-to-br from-gray-900 to-gray-800 border-2 border-purple-500/30 rounded-xl shadow-2xl max-w-sm w-full overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header with gradient */}
            <div className="bg-gradient-to-r from-purple-600/20 to-pink-600/20 border-b border-purple-500/30 p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-gray-900/50 rounded-full">
                  {getIcon()}
                </div>
                <h2 className="text-xl font-bold text-white">
                  {title}
                </h2>
              </div>
            </div>

            {/* Content */}
            <div className="p-4">
              <p className="text-gray-300 text-sm leading-relaxed">
                {message}
              </p>
            </div>

            {/* Footer with buttons */}
            <div className="bg-gray-900/50 border-t border-purple-500/20 p-4 flex gap-2 justify-end">
              <button
                onClick={onClose}
                className="px-4 py-2 bg-gray-700/50 hover:bg-gray-600/50 text-gray-300 rounded-lg text-sm font-semibold transition-all border border-gray-600 hover:border-gray-500"
              >
                {cancelText}
              </button>
              <button
                onClick={() => {
                  onConfirm()
                  onClose()
                }}
                className={`px-4 py-2 bg-gradient-to-r ${getButtonColor()} text-white rounded-lg text-sm font-semibold shadow-lg transition-all`}
              >
                {confirmText}
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  )
}

export default ConfirmationDialog
