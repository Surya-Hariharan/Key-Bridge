import { Outlet, Link, useNavigate } from 'react-router-dom'
import Aurora from './Aurora'
import Logo from './Logo'
import { useState } from 'react'
import { Navbar, NavBody, NavItems, MobileNav, MobileNavHeader, MobileNavMenu, MobileNavToggle, NavbarLogo, NavbarButton } from './AnimatedNavbar'
import { useAuthStore } from '../store/authStore'
import { FiUser, FiLogOut, FiSettings, FiLayers, FiShield } from 'react-icons/fi'

const Layout = () => {
  const [isOpen, setIsOpen] = useState(false)
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const isAdmin = user?.role === 'ADMIN'

  // Handle navigation to landing page sections
  const handleSectionClick = (sectionId) => {
    navigate('/')
    // Wait for navigation to complete, then scroll to section
    setTimeout(() => {
      const element = document.getElementById(sectionId)
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
    }, 100)
  }

  // Show different nav items for admin vs regular users
  const navItems = user ? (
    isAdmin ? [
      { name: "Features", link: "/", onClick: () => handleSectionClick('features') },
      { name: "How It Works", link: "/", onClick: () => handleSectionClick('how-it-works') },
      { name: "Admin Dashboard", link: "/admin/users" },
      { name: "Profile", link: "/profile" },
    ] : [
      { name: "Features", link: "/", onClick: () => handleSectionClick('features') },
      { name: "How It Works", link: "/", onClick: () => handleSectionClick('how-it-works') },
      { name: "Dashboard", link: "/dashboard" },
      { name: "Sessions", link: "/sessions" },
    ]
  ) : [
    { name: "Features", link: "/", onClick: () => handleSectionClick('features') },
    { name: "How it Works", link: "/", onClick: () => handleSectionClick('how-it-works') },
  ]

  const handleLogout = () => {
    logout()
    navigate('/')  // Redirect to landing page for smooth UX
  }

  return (
    <div className="min-h-screen bg-gray-950 relative overflow-hidden">
      {/* Aurora Background */}
      <div className="fixed inset-0 z-0">
        <Aurora
          colorStops={["#3A29FF", "#FF94B4", "#FF3232"]}
          blend={0.5}
          amplitude={1.0}
          speed={0.5}
        />
      </div>
      
      {/* Content overlay */}
      <div className="relative z-10" style={{ marginTop: '45px' }}>
        {/* Animated Glass Navbar */}
        <Navbar>
          {/* Desktop Navbar */}
          <NavBody>
            <Link to="/" className="relative z-20 flex items-center space-x-3 px-2 py-1">
              <Logo size="default" />
              <span className="text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
                Key-Bridge
              </span>
            </Link>
            <NavItems items={navItems} />
            <div className="flex items-center space-x-3 relative z-20">
              <Link to="/profile" className="text-gray-300 hover:text-white transition-colors">
                <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center shadow-lg shadow-purple-500/30">
                  <span className="text-white text-sm font-medium">
                    {user?.email?.charAt(0).toUpperCase()}
                  </span>
                </div>
              </Link>
              <button
                onClick={handleLogout}
                className="px-4 py-2 bg-gray-800/60 border border-purple-500/30 text-gray-300 rounded-lg font-medium hover:bg-gray-700/60 hover:text-white transition-all flex items-center"
              >
                <FiLogOut className="mr-2" />
                Logout
              </button>
            </div>
          </NavBody>

          {/* Mobile Navbar */}
          <MobileNav>
            <MobileNavHeader>
              <Link to="/" className="relative z-20 flex items-center space-x-3 px-2 py-1">
                <Logo size="default" />
                <span className="text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
                  Key-Bridge
                </span>
              </Link>
              <MobileNavToggle isOpen={isOpen} onClick={() => setIsOpen(!isOpen)} />
            </MobileNavHeader>
            <MobileNavMenu isOpen={isOpen} onClose={() => setIsOpen(false)}>
              {navItems.map((item, idx) => (
                item.onClick ? (
                  <button
                    key={idx}
                    onClick={() => {
                      setIsOpen(false)
                      item.onClick()
                    }}
                    className="w-full text-left px-4 py-2 text-gray-300 hover:text-white hover:bg-purple-500/10 rounded-lg transition-colors"
                  >
                    {item.name}
                  </button>
                ) : (
                  <Link
                    key={idx}
                    to={item.link}
                    onClick={() => setIsOpen(false)}
                    className="w-full text-left px-4 py-2 text-gray-300 hover:text-white hover:bg-purple-500/10 rounded-lg transition-colors"
                  >
                    {item.name}
                  </Link>
                )
              ))}
              <div className="flex flex-col gap-3 w-full pt-4 border-t border-purple-500/20">
                <Link
                  to="/profile"
                  onClick={() => setIsOpen(false)}
                  className="w-full text-left px-4 py-2 text-gray-300 hover:text-white hover:bg-purple-500/10 rounded-lg transition-colors flex items-center"
                >
                  <FiUser className="mr-2" />
                  Profile
                </Link>
                <button
                  onClick={() => {
                    setIsOpen(false)
                    handleLogout()
                  }}
                  className="w-full text-left px-4 py-2 text-gray-300 hover:text-white hover:bg-purple-500/10 rounded-lg transition-colors flex items-center"
                >
                  <FiLogOut className="mr-2" />
                  Logout
                </button>
              </div>
            </MobileNavMenu>
          </MobileNav>
        </Navbar>

        {/* Main Content - Centered */}
        <main className="min-h-[calc(100vh-200px)] py-8">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <Outlet />
          </div>
        </main>
        
        {/* Footer */}
        <footer className="bg-gray-950/60 backdrop-blur-xl text-gray-400 py-12 px-4 sm:px-6 lg:px-8 border-t border-purple-500/20">
          <div className="max-w-7xl mx-auto text-center">
            <div className="flex items-center justify-center mb-4">
              <Logo size="small" />
              <span className="ml-3 text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">Key-Bridge</span>
            </div>
            <p className="mb-4 text-gray-300">
              Secure file transfer with end-to-end encryption
            </p>
            <p className="text-sm text-gray-400">
              © 2025 Key-Bridge. All rights reserved.
            </p>
          </div>
        </footer>
      </div>
    </div>
  )
}

export default Layout
