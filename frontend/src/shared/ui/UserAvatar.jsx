import { Link } from 'react-router-dom'

/**
 * UserAvatar component - Displays user profile picture or initials-based avatar
 * @param {Object} props
 * @param {Object} props.user - User object with email, first_name, last_name, profile_picture_url
 * @param {string} props.size - Size variant: 'sm', 'md', 'lg', 'xl'
 * @param {boolean} props.clickable - Whether avatar should be clickable/link to profile
 * @param {string} props.className - Additional CSS classes
 */
const UserAvatar = ({ user, size = 'md', clickable = false, className = '' }) => {
  // Size mappings
  const sizeClasses = {
    xs: 'w-6 h-6 text-xs',
    sm: 'w-8 h-8 text-sm',
    md: 'w-10 h-10 text-base',
    lg: 'w-16 h-16 text-2xl',
    xl: 'w-24 h-24 text-4xl'
  }

  // Generate initials from name or email
  const getInitials = () => {
    if (user?.first_name && user?.last_name) {
      return `${user.first_name[0]}${user.last_name[0]}`.toUpperCase()
    } else if (user?.first_name) {
      return user.first_name.slice(0, 2).toUpperCase()
    } else if (user?.email) {
      const emailName = user.email.split('@')[0]
      return emailName.slice(0, 2).toUpperCase()
    }
    return 'U'
  }

  // Generate consistent gradient colors based on email
  const getGradientColors = () => {
    if (!user?.email) return 'from-purple-500 to-pink-500'
    
    const gradients = [
      'from-purple-500 to-pink-500',
      'from-blue-500 to-cyan-500',
      'from-pink-500 to-rose-500',
      'from-indigo-500 to-purple-500',
      'from-cyan-500 to-blue-500',
      'from-violet-500 to-fuchsia-500',
      'from-emerald-500 to-teal-500',
      'from-orange-500 to-amber-500'
    ]

    // Use email to deterministically select gradient
    let hash = 0
    for (let i = 0; i < user.email.length; i++) {
      hash = ((hash << 5) - hash) + user.email.charCodeAt(i)
      hash = hash & hash
    }
    const index = Math.abs(hash) % gradients.length
    return gradients[index]
  }

  const initials = getInitials()
  const gradientColors = getGradientColors()

  const avatarContent = (
    <div className={`${sizeClasses[size]} ${className} rounded-full flex items-center justify-center shadow-lg ${
      user?.profile_picture_url 
        ? '' 
        : `bg-gradient-to-br ${gradientColors} shadow-purple-500/30`
    } overflow-hidden transition-all`}>
      {user?.profile_picture_url ? (
        <img 
          src={user.profile_picture_url} 
          alt={user?.name || user?.email || 'User'} 
          className="w-full h-full object-cover"
          onError={(e) => {
            // Fallback to initials if image fails to load
            e.target.style.display = 'none'
            e.target.nextSibling.style.display = 'flex'
          }}
        />
      ) : null}
      <span 
        className={`text-white font-medium ${user?.profile_picture_url ? 'hidden' : 'flex'} items-center justify-center w-full h-full`}
        style={{ display: user?.profile_picture_url ? 'none' : 'flex' }}
      >
        {initials}
      </span>
    </div>
  )

  if (clickable) {
    return (
      <Link to="/profile" className="block hover:opacity-80 transition-opacity">
        {avatarContent}
      </Link>
    )
  }

  return avatarContent
}

export default UserAvatar
