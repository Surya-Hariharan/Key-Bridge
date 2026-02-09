import { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import storage from '../utils/storage';
import InterceptXLogo from './InterceptXLogo';

const GlassNavbar = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 50);
    };

    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleLogout = () => {
    try {
      storage.removeItem('interceptx_token');
      storage.removeItem('token');
      storage.removeItem('user');
      storage.removeItem('username');
      navigate('/login');
    } catch (error) {
      console.error('Logout error:', error);
      window.location.href = '/login';
    }
  };

  const navItems = [
    { path: '/home', label: 'HOME', icon: '◉' },
    { path: '/intercept', label: 'INTERCEPT', icon: '⊗' },
    { path: '/dashboard', label: 'DASHBOARD', icon: '◈' },
    { path: '/keybridge', label: 'KEYBRIDGE', icon: '⦿' },
  ];

  return (
    <motion.nav
      initial={{ y: -100, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.8, ease: "easeOut" }}
      className={`fixed top-6 left-6 right-6 z-50 rounded-2xl transition-all duration-300 ${
        scrolled ? 'bg-black/80 backdrop-blur-2xl border border-cyan-500/30 shadow-xl shadow-cyan-500/10' : 'bg-black/40 backdrop-blur-xl border border-cyan-500/10'
      }`}
    >
      <div className="max-w-7xl mx-auto px-8 py-4">
        <div className="flex items-center justify-between">
          {/* Logo Section */}
          <motion.div 
            className="flex items-center gap-4"
            whileHover={{ scale: 1.02 }}
            transition={{ type: "spring", stiffness: 400 }}
          >
            <InterceptXLogo className="w-12 h-12" variant="default" />
            <div className="flex flex-col">
              <span className="text-cyan-400 text-2xl font-bold tracking-[0.3em] font-mono">INTERCEPTX</span>
              <span className="text-cyan-600 text-[8px] font-mono tracking-widest">SESSION MONITORING SYSTEM</span>
            </div>
          </motion.div>

          {/* Navigation Links */}
          <div className="flex items-center gap-1">
            {navItems.map((item) => {
              const isActive = location.pathname === item.path;
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className="relative group"
                >
                  <motion.div
                    className={`relative px-6 py-2 font-mono text-xs tracking-widest transition-all duration-300 ${
                      isActive 
                        ? 'text-cyan-400' 
                        : 'text-gray-500 hover:text-cyan-300'
                    }`}
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                  >
                    {/* Corner brackets */}
                    <span className={`absolute top-0 left-0 w-2 h-2 border-t border-l transition-colors duration-300 ${
                      isActive ? 'border-cyan-400' : 'border-gray-700 group-hover:border-cyan-500'
                    }`} />
                    <span className={`absolute top-0 right-0 w-2 h-2 border-t border-r transition-colors duration-300 ${
                      isActive ? 'border-cyan-400' : 'border-gray-700 group-hover:border-cyan-500'
                    }`} />
                    <span className={`absolute bottom-0 left-0 w-2 h-2 border-b border-l transition-colors duration-300 ${
                      isActive ? 'border-cyan-400' : 'border-gray-700 group-hover:border-cyan-500'
                    }`} />
                    <span className={`absolute bottom-0 right-0 w-2 h-2 border-b border-r transition-colors duration-300 ${
                      isActive ? 'border-cyan-400' : 'border-gray-700 group-hover:border-cyan-500'
                    }`} />
                    
                    {item.label}
                    
                    {isActive && (
                      <motion.div
                        layoutId="activeIndicator"
                        className="absolute -bottom-1 left-0 right-0 h-[2px] bg-gradient-to-r from-transparent via-cyan-500 to-transparent"
                        transition={{ type: "spring", stiffness: 380, damping: 30 }}
                      />
                    )}
                  </motion.div>
                </Link>
              );
            })}
          </div>

          {/* Status & Logout */}
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <motion.div
                className="w-2 h-2 bg-cyan-400 rounded-full"
                animate={{
                  opacity: [1, 0.3, 1],
                  scale: [1, 1.2, 1],
                }}
                transition={{
                  duration: 2,
                  repeat: Infinity,
                  ease: "easeInOut"
                }}
              />
              <span className="text-cyan-400 text-xs font-mono tracking-wider">ONLINE</span>
            </div>
            
            <motion.button
              onClick={handleLogout}
              className="relative px-4 py-2 font-mono text-xs tracking-widest text-gray-500 hover:text-red-400 transition-colors duration-300 group"
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              <span className="absolute top-0 left-0 w-1 h-1 border-t border-l border-red-500/30 group-hover:border-red-500" />
              <span className="absolute bottom-0 right-0 w-1 h-1 border-b border-r border-red-500/30 group-hover:border-red-500" />
              EXIT
            </motion.button>
          </div>
        </div>

        {/* Bottom edge glow */}
        <div className="absolute bottom-0 left-1/4 right-1/4 h-px bg-gradient-to-r from-transparent via-cyan-500/30 to-transparent" />
      </div>
    </motion.nav>
  );
};

export default GlassNavbar;
