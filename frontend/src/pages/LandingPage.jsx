import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { FiShield, FiLock, FiZap, FiArrowRight, FiCheck, FiLogOut } from 'react-icons/fi'
import Aurora from '../components/Aurora'
import ChromaGrid from '../components/ChromaGrid'
import MagicBento from '../components/MagicBento'
import { Navbar, NavBody, NavItems, MobileNav, MobileNavHeader, MobileNavMenu, MobileNavToggle, NavbarLogo, NavbarButton } from '../components/AnimatedNavbar'
import { useState, useRef } from 'react'
import Logo from '../components/Logo'
import { useAuthStore } from '../store/authStore'

const LandingPage = () => {
  const [isOpen, setIsOpen] = useState(false);
  const featuresRef = useRef(null);
  const howItWorksRef = useRef(null);
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();

  const isAdmin = user?.role === 'ADMIN';

  const isAdmin = user?.role === 'ADMIN';

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const handleNavScroll = (section) => {
    const offset = 100; // Offset to account for navbar height
    if (section === "features" && featuresRef.current) {
      const elementPosition = featuresRef.current.getBoundingClientRect().top + window.pageYOffset;
      window.scrollTo({ top: elementPosition - offset, behavior: "smooth" });
    }
    if (section === "how-it-works" && howItWorksRef.current) {
      const elementPosition = howItWorksRef.current.getBoundingClientRect().top + window.pageYOffset;
      window.scrollTo({ top: elementPosition - offset, behavior: "smooth" });
    }
  };

  const navItems = user ? [
    ...(isAdmin ? [
      { name: "Admin Dashboard", link: "/admin" },
    ] : [
      { name: "Dashboard", link: "/dashboard" },
      { name: "Sessions", link: "/sessions" },
    ]),
    { name: "Features", link: "#features", onClick: () => handleNavScroll("features") },
    { name: "How It Works", link: "#how-it-works", onClick: () => handleNavScroll("how-it-works") },
    { name: "Profile", link: "/profile" },
  ] : [
    { name: "Features", link: "#features", onClick: () => handleNavScroll("features") },
    { name: "How It Works", link: "#how-it-works", onClick: () => handleNavScroll("how-it-works") },
  ];

  const features = [
    {
      icon: FiShield,
      title: 'End-to-End Encryption',
      description: 'Your files are encrypted with military-grade AES-256-GCM encryption'
    },
    {
      icon: FiLock,
      title: 'Diffie-Hellman Key Exchange',
      description: 'Secure key exchange protocol ensures only you and your recipient can decrypt'
    },
    {
      icon: FiZap,
      title: 'Fast & Secure',
      description: 'Lightning-fast transfers with enterprise-level security standards'
    }
  ]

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
          <NavbarLogo />
          <NavItems items={navItems} />
          <div className="flex items-center space-x-3 relative z-20">
            {user ? (
              <>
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
            <MobileNavToggle isOpen={isOpen} onClick={() => setIsOpen(!isOpen)} />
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
                >
                  {item.name}
                </Link>
              )
            })}
            <div className="flex flex-col gap-3 w-full pt-4 border-t border-purple-500/20">
              {user ? (
                <>
                  <Link
                    to="/profile"
                    onClick={() => setIsOpen(false)}
                    className="w-full text-center px-5 py-2 text-gray-300 border border-purple-500/30 rounded-lg hover:bg-purple-500/10 transition-all font-medium"
                  >
                    Profile
                  </Link>
                  <button
                    onClick={() => {
                      setIsOpen(false)
                      handleLogout()
                    }}
                    className="w-full text-center px-5 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg hover:shadow-lg hover:shadow-purple-500/50 transition-all font-medium"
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
                  >
                    Login
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setIsOpen(false)}
                    className="w-full text-center px-5 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg hover:shadow-lg hover:shadow-purple-500/50 transition-all font-medium"
                  >
                    Get Started
                  </Link>
                </>
              )}
            </div>
          </MobileNavMenu>
        </MobileNav>
      </Navbar>

      {/* Hero Section */}
      <section className="pt-44 pb-20 px-4 sm:px-6 lg:px-8 mt-20">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-center"
          >
            <h1 className="text-5xl sm:text-6xl lg:text-7xl font-bold text-white mb-6">
              Secure File Transfer
              <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-purple-400 via-pink-400 to-purple-400">
                Made Simple
              </span>
            </h1>
            <p className="text-xl text-gray-200 mb-8 max-w-3xl mx-auto">
              Transfer your sensitive files with confidence using end-to-end encryption
              and Diffie-Hellman key exchange protocol
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link
                to="/register"
                className="text-lg px-8 py-3 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg hover:shadow-lg hover:shadow-purple-500/50 transition-all font-medium flex items-center justify-center"
              >
                Start Secure Transfer
                <FiArrowRight className="ml-2" />
              </Link>
              <button className="text-lg px-8 py-3 border border-purple-500/30 text-white rounded-lg hover:bg-purple-500/10 transition-all font-medium">
                Learn More
              </button>
            </div>
          </motion.div>
        </div>
      </section>
          

      {/* Feature Overview Section*/}
      <section ref={featuresRef} id="features" className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold text-white mb-4">
              Features Overview
            </h2>
          </motion.div>

          <div className="flex justify-center">
            <MagicBento 
              textAutoHide={true}
              enableStars={true}
              enableSpotlight={true}
              enableBorderGlow={true}
              enableTilt={true}
              enableMagnetism={true}
              clickEffect={true}
              spotlightRadius={300}
              particleCount={12}
              glowColor="132, 0, 255"
            />
          </div>
        </div>
      </section>

      {/* Security Features with ChromaGrid */}
      <section ref={howItWorksRef} id="how-it-works" className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold text-white mb-4">
              How Key-Bridge Works
            </h2>
            <p className="text-xl text-gray-200 max-w-2xl mx-auto">
              End-to-end encrypted file transfer in 6 simple steps
            </p>
          </motion.div>

          <div style={{ height: '700px', position: 'relative' }}>
            <ChromaGrid 
              items={[
                {
                  title: 'Step 1',
                  subtitle: 'Create Session',
                  handle: 'Enter recipient email and set file expiration time. Upload file with drag-and-drop (up to 100MB).',
                  borderColor: '#8B5CF6',
                  gradient: 'linear-gradient(145deg, #8B5CF6, #000)',
                },
                {
                  title: 'Step 2',
                  subtitle: 'Diffie-Hellman Key Exchange',
                  handle: 'Automatic 2048-bit key generation establishes shared secret. No keys transmitted over network.',
                  borderColor: '#EC4899',
                  gradient: 'linear-gradient(180deg, #EC4899, #000)',
                },
                {
                  title: 'Step 3',
                  subtitle: 'Client-Side Encryption',
                  handle: 'File encrypted in your browser using AES-256-GCM. Server never sees plaintext. Zero-knowledge.',
                  borderColor: '#A78BFA',
                  gradient: 'linear-gradient(165deg, #A78BFA, #000)',
                },
                {
                  title: 'Step 4',
                  subtitle: 'Secure Upload',
                  handle: 'Encrypted file transferred via TLS 1.3. Progress tracking with pause/resume support.',
                  borderColor: '#F472B6',
                  gradient: 'linear-gradient(195deg, #F472B6, #000)',
                },
                {
                  title: 'Step 5',
                  subtitle: 'OOB Token Delivery',
                  handle: 'Recipient receives secure email with authentication token. One-time access link included.',
                  borderColor: '#C084FC',
                  gradient: 'linear-gradient(225deg, #C084FC, #000)',
                },
                {
                  title: 'Step 6',
                  subtitle: 'Decrypt & Download',
                  handle: 'Recipient authenticates and downloads. File decrypted client-side. Session auto-expires.',
                  borderColor: '#E879F9',
                  gradient: 'linear-gradient(135deg, #E879F9, #000)',
                }
              ]}
              radius={300}
              damping={0.45}
              fadeOut={0.6}
              ease="power3.out"
            />
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="max-w-4xl mx-auto text-center"
        >
          <h2 className="text-4xl font-bold text-white mb-4">
            Ready to Secure Your Files?
          </h2>
          <p className="text-xl text-gray-200 mb-8">
            Join thousands of users who trust Key-Bridge for secure file transfers
          </p>
          <Link
            to="/register"
            className="inline-flex items-center px-8 py-4 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg font-bold text-lg hover:shadow-lg hover:shadow-purple-500/50 transition-all"
          >
            Get Started Free
            <FiArrowRight className="ml-2" />
          </Link>
        </motion.div>
      </section>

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

export default LandingPage
