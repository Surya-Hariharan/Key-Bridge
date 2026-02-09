import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import HyperspeedBackground from '../components/HyperspeedBackground';
import GlassNavbar from '../components/GlassNavbar';
import Footer from '../components/Footer';
import BlurText from '../components/BlurText';
import { isAuthenticated } from '../services/auth';

const Landing = () => {
  const navigate = useNavigate();
  const [scrollY, setScrollY] = useState(0);

  useEffect(() => {
    if (!isAuthenticated()) {
      navigate('/login');
      return;
    }

    const handleScroll = () => setScrollY(window.scrollY);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, [navigate]);

  const gridOpacity = Math.min(scrollY / 500, 0.3);

  return (
    <div className="min-h-screen bg-black relative">
      <div className="fixed inset-0 z-0">
        <HyperspeedBackground verdict="ok" />
      </div>
      <GlassNavbar />

      <div className="relative min-h-screen pt-24 z-10">
        {/* Grid overlay */}
        <div
          className="fixed inset-0 pointer-events-none z-0"
          style={{
            opacity: gridOpacity,
            backgroundImage: `
              linear-gradient(rgba(34, 211, 238, 0.1) 1px, transparent 1px),
              linear-gradient(90deg, rgba(34, 211, 238, 0.1) 1px, transparent 1px)
            `,
            backgroundSize: '100px 100px',
          }}
        />

        {/* Hero Section - Centered Welcome */}
        <div className="relative z-10 min-h-[80vh] flex items-center justify-center px-6">
          <div className="text-center space-y-12 max-w-5xl mx-auto">
            <div className="space-y-6">
              <h1 className="text-4xl md:text-6xl font-bold tracking-tight">
                <BlurText 
                  text="Welcome to InterceptX" 
                  className="text-4xl md:text-6xl font-bold text-cyan-400 tracking-tight"
                  direction="top"
                  animateBy="words"
                  delay={0.2}
                />
              </h1>
              
              <p className="text-lg md:text-xl text-gray-400 max-w-3xl mx-auto font-light tracking-wide">
                <BlurText 
                  text="Advanced session monitoring and integrity control system"
                  className="text-lg md:text-xl text-gray-400 font-light tracking-wide"
                  direction="bottom"
                  delay={0.6}
                  animateBy="words"
                />
              </p>
            </div>

            {/* Quick Stats */}
            <motion.div 
              className="grid grid-cols-3 gap-8 mt-16 max-w-3xl mx-auto"
              initial={{ y: 50, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ delay: 1, duration: 0.8 }}
            >
              {[
                { value: '24/7', label: 'Monitoring' },
                { value: '∞', label: 'Sessions' },
                { value: '100%', label: 'Integrity' }
              ].map((stat, i) => (
                <div key={i} className="relative group">
                  <div className="absolute inset-0 bg-cyan-500/10 rounded-2xl blur-xl group-hover:bg-cyan-500/20 transition-all duration-500" />
                  <div className="relative backdrop-blur-xl bg-black/40 border border-cyan-500/30 rounded-2xl p-6 hover:border-cyan-400/60 transition-all duration-300">
                    <div className="text-4xl font-bold text-cyan-400 mb-2 font-mono">{stat.value}</div>
                    <div className="text-sm text-gray-500 uppercase tracking-widest font-mono">{stat.label}</div>
                  </div>
                </div>
              ))}
            </motion.div>
          </div>
        </div>

        {/* Features Section */}
        <div className="relative z-10 max-w-7xl mx-auto px-6 py-24">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold text-cyan-400 mb-4 font-mono tracking-wide">SYSTEM CAPABILITIES</h2>
            <p className="text-gray-500 font-mono text-sm tracking-wider">Core features and monitoring systems</p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {[
              {
                icon: '🛡️',
                title: 'Session Protection',
                desc: 'Real-time monitoring and protection of user sessions against hijacking attempts',
                color: 'cyan'
              },
              {
                icon: '⚡',
                title: 'Instant Detection',
                desc: 'Millisecond response time for identifying suspicious session activity',
                color: 'purple'
              },
              {
                icon: '🔍',
                title: 'Deep Analysis',
                desc: 'Comprehensive behavioral analysis of session patterns and anomalies',
                color: 'blue'
              },
              {
                icon: '📊',
                title: 'Live Dashboard',
                desc: 'Visual representation of all active sessions and their integrity status',
                color: 'cyan'
              },
              {
                icon: '🔐',
                title: 'Auto Response',
                desc: 'Automated threat response and session termination when needed',
                color: 'green'
              },
              {
                icon: '📈',
                title: 'Audit Logs',
                desc: 'Complete session history and forensic analysis capabilities',
                color: 'amber'
              }
            ].map((feature, i) => (
              <motion.div
                key={i}
                initial={{ y: 50, opacity: 0 }}
                whileInView={{ y: 0, opacity: 1 }}
                transition={{ delay: i * 0.1, duration: 0.6 }}
                viewport={{ once: true }}
                whileHover={{ scale: 1.05, y: -5 }}
                className="relative group"
              >
                <div className={`absolute inset-0 bg-${feature.color}-500/5 rounded-2xl blur-xl group-hover:bg-${feature.color}-500/20 transition-all duration-500`} />
                <div className="relative backdrop-blur-xl bg-black/40 border border-cyan-500/20 rounded-2xl p-8 h-full hover:border-cyan-400/50 transition-all duration-300">
                  {/* Corner accents */}
                  <div className="absolute top-0 left-0 w-4 h-4 border-t-2 border-l-2 border-cyan-500/40 rounded-tl-md" />
                  <div className="absolute bottom-0 right-0 w-4 h-4 border-b-2 border-r-2 border-cyan-500/40 rounded-br-md" />
                  
                  <div className="text-5xl mb-4">{feature.icon}</div>
                  <h3 className="text-xl font-bold text-cyan-400 mb-3 font-mono tracking-wide">{feature.title}</h3>
                  <p className="text-gray-400 text-sm leading-relaxed">{feature.desc}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Status Panel */}
        <div className="relative z-10 max-w-7xl mx-auto px-6 py-24">
          <motion.div
            initial={{ opacity: 0, y: 50 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            viewport={{ once: true }}
            className="relative backdrop-blur-xl bg-black/40 border border-cyan-500/30 rounded-3xl p-12"
          >
            {/* Corner brackets */}
            <div className="absolute top-0 left-0 w-12 h-12 border-t-2 border-l-2 border-cyan-500/60 rounded-tl-lg" />
            <div className="absolute top-0 right-0 w-12 h-12 border-t-2 border-r-2 border-cyan-500/60 rounded-tr-lg" />
            <div className="absolute bottom-0 left-0 w-12 h-12 border-b-2 border-l-2 border-cyan-500/60 rounded-bl-lg" />
            <div className="absolute bottom-0 right-0 w-12 h-12 border-b-2 border-r-2 border-cyan-500/60 rounded-br-lg" />
            
            <div className="text-center mb-12">
              <h2 className="text-3xl font-bold text-cyan-400 mb-3 font-mono tracking-widest">SYSTEM STATUS</h2>
              <div className="flex items-center justify-center gap-3">
                <motion.div
                  className="w-3 h-3 bg-cyan-400 rounded-full"
                  animate={{
                    opacity: [1, 0.3, 1],
                    scale: [1, 1.3, 1],
                  }}
                  transition={{
                    duration: 2,
                    repeat: Infinity,
                    ease: "easeInOut"
                  }}
                />
                <span className="text-cyan-400 font-mono text-sm tracking-widest">ALL SYSTEMS OPERATIONAL</span>
              </div>
            </div>

            <div className="grid md:grid-cols-4 gap-6">
              {[
                { label: 'Network', status: 'SECURE', icon: '◉', pulse: true },
                { label: 'Database', status: 'ACTIVE', icon: '◈', pulse: true },
                { label: 'Sessions', status: 'READY', icon: '◇', pulse: true },
                { label: 'Threats', status: 'NONE', icon: '✓', pulse: false }
              ].map((item, i) => (
                <div key={i} className="relative">
                  <div className="backdrop-blur-sm bg-cyan-500/5 border border-cyan-500/20 rounded-xl p-6 text-center hover:border-cyan-400/40 transition-all duration-300">
                    <div className="text-3xl text-cyan-400 mb-3">{item.icon}</div>
                    <div className="text-gray-500 text-xs font-mono tracking-widest mb-2">{item.label}</div>
                    <div className="text-cyan-400 font-mono font-bold tracking-wider">{item.status}</div>
                    {item.pulse && (
                      <motion.div
                        className="absolute top-2 right-2 w-2 h-2 bg-cyan-400 rounded-full"
                        animate={{
                          opacity: [1, 0.3, 1],
                          scale: [1, 1.2, 1],
                        }}
                        transition={{
                          duration: 2,
                          delay: i * 0.2,
                          repeat: Infinity,
                        }}
                      />
                    )}
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        </div>

        {/* Footer */}
        <Footer />
      </div>
    </div>
  );
};

export default Landing;
