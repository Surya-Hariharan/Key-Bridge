import { motion } from 'motion/react';
import { Link } from 'react-router-dom';

const Footer = () => {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="relative z-10 border-t border-cyan-500/20 backdrop-blur-xl bg-black/40">
      <div className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid md:grid-cols-4 gap-8">
          {/* Brand Section */}
          <div className="space-y-4">
            <h3 className="text-cyan-400 text-xl font-bold tracking-widest font-mono">INTERCEPTX</h3>
            <p className="text-gray-500 text-sm font-mono leading-relaxed">
              Advanced passive session monitoring and integrity control system
            </p>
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
                }}
              />
              <span className="text-cyan-400 text-xs font-mono tracking-wider">SYSTEM OPERATIONAL</span>
            </div>
          </div>

          {/* Quick Links */}
          <div className="space-y-4">
            <h4 className="text-cyan-400 text-sm font-bold tracking-widest font-mono">QUICK LINKS</h4>
            <ul className="space-y-2">
              {[
                { to: '/home', label: 'Home' },
                { to: '/dashboard', label: 'Dashboard' },
                { to: '/intercept', label: 'Intercept' },
              ].map((link) => (
                <li key={link.to}>
                  <Link
                    to={link.to}
                    className="text-gray-500 text-sm font-mono hover:text-cyan-400 transition-colors duration-300 inline-flex items-center gap-2"
                  >
                    <span className="text-cyan-500/50">▹</span>
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Features */}
          <div className="space-y-4">
            <h4 className="text-cyan-400 text-sm font-bold tracking-widest font-mono">FEATURES</h4>
            <ul className="space-y-2 text-gray-500 text-sm font-mono">
              {[
                'Real-time Monitoring',
                'Session Protection',
                'Instant Detection',
                'Auto Response',
                'Audit Logs'
              ].map((feature) => (
                <li key={feature} className="inline-flex items-center gap-2">
                  <span className="text-cyan-500/50">◆</span>
                  {feature}
                </li>
              ))}
            </ul>
          </div>

          {/* System Info */}
          <div className="space-y-4">
            <h4 className="text-cyan-400 text-sm font-bold tracking-widest font-mono">SYSTEM</h4>
            <div className="space-y-2 text-gray-500 text-xs font-mono">
              <div className="flex justify-between border-b border-cyan-500/10 pb-2">
                <span>Version</span>
                <span className="text-cyan-400">1.0.0</span>
              </div>
              <div className="flex justify-between border-b border-cyan-500/10 pb-2">
                <span>Status</span>
                <span className="text-green-400">Active</span>
              </div>
              <div className="flex justify-between border-b border-cyan-500/10 pb-2">
                <span>Protocol</span>
                <span className="text-cyan-400">HTTPS</span>
              </div>
              <div className="flex justify-between">
                <span>Uptime</span>
                <span className="text-cyan-400">99.9%</span>
              </div>
            </div>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="mt-12 pt-8 border-t border-cyan-500/10">
          <div className="flex flex-col md:flex-row justify-between items-center gap-4">
            <p className="text-gray-600 text-xs font-mono tracking-wider">
              InterceptX observes integrity, not content.
            </p>
            <p className="text-gray-700 text-xs font-mono tracking-wider">
              © {currentYear} InterceptX Security Systems. All rights reserved.
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
