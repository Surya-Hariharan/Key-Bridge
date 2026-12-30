import { useState, useEffect, useRef } from 'react'
import { FiClock } from 'react-icons/fi'

const ExpiryCountdown = ({ expiresAt, sessionStatus, className = '' }) => {
  const [timeRemaining, setTimeRemaining] = useState('')
  const [isExpired, setIsExpired] = useState(false)
  const [urgency, setUrgency] = useState('normal') // 'normal', 'warning', 'critical'
  const [isFrozen, setIsFrozen] = useState(false)
  const frozenTimeRef = useRef(null)

  useEffect(() => {
    const calculateTimeRemaining = () => {
      // If session is completed, freeze the timer at current time
      if (sessionStatus === 'COMPLETED' && !isFrozen) {
        frozenTimeRef.current = timeRemaining
        setIsFrozen(true)
        setUrgency('completed')
        return
      }

      // If already frozen (completed), don't update
      if (isFrozen) {
        return
      }

      const now = new Date()
      const expiry = new Date(expiresAt)
      const diff = expiry - now

      if (diff <= 0) {
        setIsExpired(true)
        setTimeRemaining('00:00')
        setUrgency('expired')
        setIsFrozen(true) // Freeze at 00:00 when expired by timeout
        return
      }

      // Calculate time components
      const days = Math.floor(diff / (1000 * 60 * 60 * 24))
      const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60))
      const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60))
      const seconds = Math.floor((diff % (1000 * 60)) / 1000)

      // Set urgency level
      const totalHours = diff / (1000 * 60 * 60)
      if (totalHours < 1) {
        setUrgency('critical')
      } else if (totalHours < 6) {
        setUrgency('warning')
      } else {
        setUrgency('normal')
      }

      // Format display string
      if (days > 0) {
        setTimeRemaining(`${days}d ${hours}h ${minutes}m`)
      } else if (hours > 0) {
        setTimeRemaining(`${hours}h ${minutes}m ${seconds}s`)
      } else if (minutes > 0) {
        setTimeRemaining(`${minutes}m ${seconds}s`)
      } else {
        setTimeRemaining(`${seconds}s`)
      }
    }

    // Initial calculation
    calculateTimeRemaining()

    // Don't start interval if already frozen or completed
    if (isFrozen || sessionStatus === 'COMPLETED' || sessionStatus === 'EXPIRED') {
      return
    }

    // Update every second
    const interval = setInterval(calculateTimeRemaining, 1000)

    return () => clearInterval(interval)
  }, [expiresAt, sessionStatus, isFrozen])

  const getColorClasses = () => {
    switch (urgency) {
      case 'completed':
        return 'text-purple-400 bg-purple-500/10 border-purple-500/30'
      case 'expired':
        return 'text-red-400 bg-red-500/10 border-red-500/30'
      case 'critical':
        return 'text-red-400 bg-red-500/10 border-red-500/30 animate-pulse'
      case 'warning':
        return 'text-orange-400 bg-orange-500/10 border-orange-500/30'
      default:
        return 'text-green-400 bg-green-500/10 border-green-500/30'
    }
  }

  const getIcon = () => {
    if (urgency === 'completed') {
      return '✅'
    }
    if (isExpired) {
      return '⏰'
    }
    if (urgency === 'critical') {
      return '🔥'
    }
    return '⏳'
  }

  return (
    <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border ${getColorClasses()} ${className}`}>
      <span className="text-sm">{getIcon()}</span>
      <FiClock className="text-sm" />
      <span className="text-sm font-semibold">
        {isFrozen ? (frozenTimeRef.current || timeRemaining) : (isExpired ? '00:00' : timeRemaining)}
      </span>
    </div>
  )
}

export default ExpiryCountdown
