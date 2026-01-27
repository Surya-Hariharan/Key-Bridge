import { Link, useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { FiLogOut } from 'react-icons/fi'
import { useAuthStore } from '../../store/authStore'
import { 
  Navbar, 
  NavBody, 
  NavItems, 
  MobileNav, 
  MobileNavHeader, 
  MobileNavMenu, 
  MobileNavToggle, 
  NavbarLogo, 
  NavbarButton 
} from '../AnimatedNavbar'

const LandingNavbar = ({ onNavigate }) => {
  const [isOpen, setIsOpen] = useState(false)
  const navigate = useNavigate()
  const { user, logout } = useAuthStore()

  const isAdmin = user?.role === 'ADMIN'

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  const navItems = [
    { 
      name: "Features", 
      link: "#features", 
      onClick: () => onNavigate("features") 
    },
    { 
      name: "How It Works", 
      link: "#how-it-works", 
      onClick: () => onNavigate("how-it-works") 
    },
    ...(user ? (
      isAdmin ? [
        { name: "Admin Dashboard", link: "/admin" },
      ] : [
        { name: "Dashboard", link: "/dashboard" },
        { name: "Sessions", link: "/sessions" },
      ]
    ) : [])
  ]

  return (
    <Navbar>
      {/* Desktop Navbar */}
      <NavBody>
        <NavbarLogo />
        <NavItems items={navItems} />
        <div className="flex items-center space-x-3 relative z-20">
          {user ? (
            <>
              <Link 
                to="/profile" 
                className="text-gray-300 hover:text-white transition-colors"
                aria-label="Go to profile"
              >
                <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center shadow-lg shadow-purple-500/30">
                  <span className="text-white text-sm font-medium">
                    {user?.email?.charAt(0).toUpperCase()}
                  </span>
                </div>
              </Link>
              <button
                onClick={handleLogout}
                className="px-4 py-2 bg-gray-800/60 border border-purple-500/30 text-gray-300 rounded-lg font-medium hover:bg-gray-700/60 hover:text-white transition-all flex items-center"
                aria-label="Logout from your account"
              >
                <FiLogOut className="mr-2" aria-hidden="true" />
                Logout
              </button>
            </>
          ) : (
            <>
              <NavbarButton href="/login" as={Link} to="/login" variant="secondary">
                Login
              </NavbarButton>
              <NavbarButton href="/register" as={Link} to="/register" variant="primary">
                Get Started
              </NavbarButton>
            </>
          )}
        </div>
      </NavBody>

      {/* Mobile Navbar */}
      <MobileNav>
        <MobileNavHeader>
          <NavbarLogo />
          <MobileNavToggle 
            isOpen={isOpen} 
            onClick={() => setIsOpen(!isOpen)}
            aria-label={isOpen ? "Close menu" : "Open menu"} 
          />
        </MobileNavHeader>
        <MobileNavMenu isOpen={isOpen} onClose={() => setIsOpen(false)}>
          {navItems.map((item, idx) => {
            if (item.onClick) {
              return (
                <button
                  key={idx}
                  onClick={() => {
                    setIsOpen(false)
                    item.onClick()
                  }}
                  className="w-full text-left px-4 py-2 text-gray-300 hover:text-white hover:bg-purple-500/10 rounded-lg transition-colors"
                  aria-label={`Navigate to ${item.name}`}
                >
                  {item.name}
                </button>
              )
            }
            
            return (
              <Link
                key={idx}
                to={item.link}
                onClick={() => setIsOpen(false)}
                className="w-full text-left px-4 py-2 text-gray-300 hover:text-white hover:bg-purple-500/10 rounded-lg transition-colors"
                aria-label={`Go to ${item.name}`}
              >
                {item.name}
              </Link>
            )
          })}
          <div className="flex flex-col gap-3 w-full pt-4 border-t border-purple-500/20">
            {user ? (
              <>
                <button
                  onClick={() => {
                    setIsOpen(false)
                    handleLogout()
                  }}
                  className="w-full text-center px-5 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg hover:shadow-lg hover:shadow-purple-500/50 transition-all font-medium"
                  aria-label="Logout from your account"
                >
                  Logout
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  onClick={() => setIsOpen(false)}
                  className="w-full text-center px-5 py-2 text-gray-300 border border-purple-500/30 rounded-lg hover:bg-purple-500/10 transition-all font-medium"
                  aria-label="Login to your account"
                >
                  Login
                </Link>
                <Link
                  to="/register"
                  onClick={() => setIsOpen(false)}
                  className="w-full text-center px-5 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg hover:shadow-lg hover:shadow-purple-500/50 transition-all font-medium"
                  aria-label="Create a new account"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>
        </MobileNavMenu>
      </MobileNav>
    </Navbar>
  )
}

export default LandingNavbar
