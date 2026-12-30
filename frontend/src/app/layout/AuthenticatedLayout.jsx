import { authAPI } from '../../api/accounts.js'
import { Outlet, Link, useNavigate } from 'react-router-dom'
import AuroraBackground from '../../shared/visuals/AuroraBackground.jsx'
import BrandLogo from '../../shared/ui/BrandLogo.jsx'
import UserAvatar from '../../shared/ui/UserAvatar.jsx'
import { useState } from 'react'
import { Navbar, NavBody, NavItems, MobileNav, MobileNavHeader, MobileNavMenu, MobileNavToggle, NavbarLogo, NavbarButton } from './AnimatedNavigation.jsx'
import { useAuthStore } from '../../features/auth/auth-store.js'
import { FiUser, FiLogOut, FiSettings, FiLayers, FiShield } from 'react-icons/fi'

const AuthenticatedLayout = () => {
  const [isOpen, setIsOpen] = useState(false)
  const { user } = useAuthStore()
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
    void authAPI.logout().catch(() => {})
    navigate('/')  // Redirect to landing page for smooth UX
  }

  return (
    <div className="min-h-screen bg-gray-950 relative overflow-hidden flex flex-col">
      {/* Aurora Background */}
      <div className="fixed inset-0 z-0">
        <AuroraBackground
          colorStops={["#3A29FF", "#FF94B4", "#FF3232"]}
          blend={0.5}
          amplitude={1.0}
          speed={0.5}
        />
      </div>
      
      {/* Content overlay */}
      <div className="relative z-10 flex flex-col min-h-screen flex-1" style={{ marginTop: '45px' }}>
        {/* Animated Glass Navbar */}
        <Navbar>
          {/* Desktop Navbar */}
          <NavBody>
            <Link to="/" className="relative z-20 flex items-center space-x-3 px-2 py-1">
              <BrandLogo size="default" />
              <span className="text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
                Key-Bridge
              </span>
            </Link>
            <NavItems items={navItems} />
            <div className="flex items-center space-x-3 relative z-20">
              <UserAvatar user={user} size="md" clickable={true} />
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
                <BrandLogo size="default" />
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
        <main className="flex-1 py-8">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <Outlet />
          </div>
        </main>
        
        {/* Footer */}
        <footer className="mt-auto bg-gray-950/60 backdrop-blur-xl text-gray-400 py-12 px-4 sm:px-6 lg:px-8 border-t border-purple-500/20">
          <div className="max-w-7xl mx-auto">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-8">
              {/* Logo and About */}
              <div className="md:col-span-2">
                <div className="flex items-center mb-4">
                  <BrandLogo size="small" />
                  <span className="ml-3 text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">Key-Bridge</span>
                </div>
                <p className="text-gray-300 mb-4 max-w-md">
                  File transfers with email invitations and AES-256-GCM encrypted storage.
                </p>
                <div className="flex gap-4">
                  <a href="#" className="text-gray-400 hover:text-purple-400 transition-colors">
                    <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 24 24"><path d="M12 0C5.374 0 0 5.373 0 12c0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23A11.509 11.509 0 0112 5.803c1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576C20.566 21.797 24 17.3 24 12c0-6.627-5.373-12-12-12z"/></svg>
                  </a>
                  <a href="#" className="text-gray-400 hover:text-purple-400 transition-colors">
                    <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 24 24"><path d="M23.953 4.57a10 10 0 01-2.825.775 4.958 4.958 0 002.163-2.723c-.951.555-2.005.959-3.127 1.184a4.92 4.92 0 00-8.384 4.482C7.69 8.095 4.067 6.13 1.64 3.162a4.822 4.822 0 00-.666 2.475c0 1.71.87 3.213 2.188 4.096a4.904 4.904 0 01-2.228-.616v.06a4.923 4.923 0 003.946 4.827 4.996 4.996 0 01-2.212.085 4.936 4.936 0 004.604 3.417 9.867 9.867 0 01-6.102 2.105c-.39 0-.779-.023-1.17-.067a13.995 13.995 0 007.557 2.209c9.053 0 13.998-7.496 13.998-13.985 0-.21 0-.42-.015-.63A9.935 9.935 0 0024 4.59z"/></svg>
                  </a>
                  <a href="#" className="text-gray-400 hover:text-purple-400 transition-colors">
                    <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 24 24"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>
                  </a>
                </div>
              </div>
              
              {/* Features */}
              <div>
                <h3 className="text-white font-semibold mb-4">Features</h3>
                <ul className="space-y-2">
                  <li><a href="#" className="hover:text-purple-400 transition-colors">AES-256-GCM Encryption</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Email Invitations</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Session Management</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Audit Logs</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Multi-file Support</a></li>
                </ul>
              </div>
              
              {/* Resources */}
              <div>
                <h3 className="text-white font-semibold mb-4">Resources</h3>
                <ul className="space-y-2">
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Documentation</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">API Reference</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Security Guide</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Privacy Policy</a></li>
                  <li><a href="#" className="hover:text-purple-400 transition-colors">Terms of Service</a></li>
                </ul>
              </div>
            </div>
            
            {/* Bottom Bar */}
            <div className="pt-8 border-t border-purple-500/20 text-center">
              <p className="text-sm text-gray-400">
                © 2025 Key-Bridge. All rights reserved. Built with ❤️ for secure communications.
              </p>
            </div>
          </div>
        </footer>
      </div>
    </div>
  )
}

export default AuthenticatedLayout
