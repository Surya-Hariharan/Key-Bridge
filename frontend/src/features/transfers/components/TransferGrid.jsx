import ChromaGrid from '../../../shared/visuals/ChromaGrid.jsx'
import { FiLock, FiUnlock, FiClock, FiCheckCircle } from 'react-icons/fi'

const TransferGrid = ({ sessions }) => {
  const getStatusIcon = (status) => {
    switch (status) {
      case 'ACTIVE':
        return '🟢'
      case 'PENDING':
        return '🟡'
      case 'SUSPENDED':
        return '🔴'
      case 'COMPLETED':
        return '✅'
      case 'EXPIRED':
        return '⏰'
      default:
        return '⚪'
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'ACTIVE':
        return '#10B981'
      case 'PENDING':
        return '#F59E0B'
      case 'SUSPENDED':
        return '#EF4444'
      case 'COMPLETED':
        return '#3B82F6'
      case 'EXPIRED':
        return '#6B7280'
      default:
        return '#9CA3AF'
    }
  }

  const getStatusGradient = (status) => {
    const color = getStatusColor(status)
    return `linear-gradient(145deg, ${color}, #000)`
  }

  const items = sessions.map(session => ({
    image: `https://ui-avatars.com/api/?name=${session.sender_email || 'User'}&size=300&background=random`,
    title: session.session_id.substring(0, 8).toUpperCase(),
    subtitle: session.status,
    handle: session.receiver_email || 'No recipient',
    location: new Date(session.created_at).toLocaleDateString(),
    borderColor: getStatusColor(session.status),
    gradient: getStatusGradient(session.status),
    url: null // No external link for sessions
  }))

  return (
    <div style={{ minHeight: '600px', position: 'relative' }} className="rounded-lg">
      <ChromaGrid 
        items={items}
        radius={300}
        damping={0.45}
        fadeOut={0.6}
        ease="power3.out"
      />
    </div>
  )
}

export default TransferGrid
