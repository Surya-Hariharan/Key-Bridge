import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { FiShield, FiLock, FiZap, FiArrowRight, FiCheck } from 'react-icons/fi'
import Aurora from '../components/Aurora'
import ChromaGrid from '../components/ChromaGrid'
import MagicBento from '../components/MagicBento'

const LandingPage = () => {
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
      <div className="relative z-10">
      {/* Navbar */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-gray-950/40 backdrop-blur-xl border-b border-purple-500/20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center">
              <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-lg flex items-center justify-center shadow-lg shadow-purple-500/50">
                <span className="text-white font-bold text-xl">KB</span>
              </div>
              <span className="ml-3 text-2xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
                Key-Bridge
              </span>
            </div>
            <div className="flex items-center space-x-4">
              <Link
                to="/login"
                className="px-5 py-2 text-gray-300 hover:text-purple-400 border border-purple-500/30 rounded-lg hover:bg-purple-500/10 transition-all font-medium"
              >
                Login
              </Link>
              <Link
                to="/register"
                className="px-5 py-2 bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-lg hover:shadow-lg hover:shadow-purple-500/50 transition-all font-medium"
              >
                Get Started Free
              </Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="pt-32 pb-20 px-4 sm:px-6 lg:px-8">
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

      {/* Features Section */}
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold text-white mb-4">
              Why Choose Key-Bridge?
            </h2>
            <p className="text-xl text-gray-200 max-w-2xl mx-auto">
              Enterprise-grade security meets user-friendly design
            </p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-8">
            {features.map((feature, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.2 }}
                className="bg-gray-900/40 backdrop-blur-lg border border-purple-500/20 rounded-xl shadow-lg p-6 hover:shadow-2xl hover:shadow-purple-500/20 hover:bg-gray-900/60 transition-all duration-300"
              >
                <div className="w-16 h-16 bg-gradient-to-br from-purple-500 to-pink-500 rounded-2xl flex items-center justify-center mb-4 shadow-lg shadow-purple-500/50">
                  <feature.icon size={32} className="text-white" />
                </div>
                <h3 className="text-2xl font-bold text-white mb-2">
                  {feature.title}
                </h3>
                <p className="text-gray-300">
                  {feature.description}
                </p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold text-white mb-4">
              How It Works
            </h2>
            <p className="text-xl text-gray-200 max-w-2xl mx-auto">
              Six simple steps to secure file transfer
            </p>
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
      <section className="py-20 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-4xl font-bold text-white mb-4">
              What Makes Key-Bridge Unique?
            </h2>
            <p className="text-xl text-gray-200 max-w-2xl mx-auto">
              Revolutionary features that set us apart from traditional file transfer services
            </p>
          </motion.div>

          <div style={{ height: '600px', position: 'relative' }}>
            <ChromaGrid 
              items={[
                {
                  image: 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PHJlY3Qgd2lkdGg9IjMwMCIgaGVpZ2h0PSIzMDAiIGZpbGw9IiMwNjAwMTAiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZm9udC1zaXplPSI4MCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZG9taW5hbnQtYmFzZWxpbmU9Im1pZGRsZSI+8J+agDwvdGV4dD48L3N2Zz4=',
                  title: '🚀 Client-Side Encryption',
                  subtitle: 'Files encrypted in your browser before upload. Server NEVER accesses plaintext. True zero-knowledge architecture. Your data, your keys, your control. Industry-first approach to file security.',
                  handle: 'Innovation #1',
                  borderColor: '#8B5CF6',
                  gradient: 'linear-gradient(145deg, #8B5CF6, #000)',
                },
                {
                  image: 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PHJlY3Qgd2lkdGg9IjMwMCIgaGVpZ2h0PSIzMDAiIGZpbGw9IiMwNjAwMTAiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZm9udC1zaXplPSI4MCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZG9taW5hbnQtYmFzZWxpbmU9Im1pZGRsZSI+8J+XneKAneKZpO+4jzwvdGV4dD48L3N2Zz4=',
                  title: '🗝️♤ Out-of-Band Token',
                  subtitle: 'Unique OOB (Out-of-Band) authentication token sent via separate secure channel. Multi-factor verification ensures only intended recipient accesses files. Patent-pending security protocol.',
                  handle: 'Innovation #2',
                  borderColor: '#EC4899',
                  gradient: 'linear-gradient(180deg, #EC4899, #000)',
                },
                {
                  image: 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PHJlY3Qgd2lkdGg9IjMwMCIgaGVpZ2h0PSIzMDAiIGZpbGw9IiMwNjAwMTAiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZm9udC1zaXplPSI4MCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZG9taW5hbnQtYmFzZWxpbmU9Im1pZGRsZSI+4pqh77iPPC90ZXh0Pjwvc3ZnPg==',
                  title: '⚡ Real-Time MITM Detection',
                  subtitle: 'Advanced cryptographic signature verification detects man-in-the-middle attacks in real-time. Automated alerts and session termination. First file transfer service with active threat monitoring.',
                  handle: 'Innovation #3',
                  borderColor: '#A78BFA',
                  gradient: 'linear-gradient(165deg, #A78BFA, #000)',
                },
                {
                  image: 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PHJlY3Qgd2lkdGg9IjMwMCIgaGVpZ2h0PSIzMDAiIGZpbGw9IiMwNjAwMTAiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZm9udC1zaXplPSI4MCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZG9taW5hbnQtYmFzZWxpbmU9Im1pZGRsZSI+8J+MkzwvdGV4dD48L3N2Zz4=',
                  title: '🌓 Perfect Forward Secrecy',
                  subtitle: 'Each session generates unique ephemeral keys using Diffie-Hellman 2048-bit protocol. Compromised future keys cannot decrypt past sessions. Military-grade protection for your sensitive data.',
                  handle: 'Innovation #4',
                  borderColor: '#F472B6',
                  gradient: 'linear-gradient(195deg, #F472B6, #000)',
                },
                {
                  image: 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PHJlY3Qgd2lkdGg9IjMwMCIgaGVpZ2h0PSIzMDAiIGZpbGw9IiMwNjAwMTAiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZm9udC1zaXplPSI4MCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZG9taW5hbnQtYmFzZWxpbmU9Im1pZGRsZSI+8J+TiTwvdGV4dD48L3N2Zz4=',
                  title: '📉 Automated Expiration',
                  subtitle: 'Smart auto-deletion system removes encrypted files after expiry or successful download. Configurable retention policies. Zero data persistence. Compliance-ready for GDPR, HIPAA, and SOC 2.',
                  handle: 'Innovation #5',
                  borderColor: '#C084FC',
                  gradient: 'linear-gradient(225deg, #C084FC, #000)',
                },
                {
                  image: 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PHJlY3Qgd2lkdGg9IjMwMCIgaGVpZ2h0PSIzMDAiIGZpbGw9IiMwNjAwMTAiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZm9udC1zaXplPSI4MCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZG9taW5hbnQtYmFzZWxpbmU9Im1pZGRsZSI+8J+TizwvdGV4dD48L3N2Zz4=',
                  title: '📋 Immutable Audit Trail',
                  subtitle: 'Blockchain-inspired immutable logging tracks every action. Tamper-proof records for compliance and forensics. Complete transparency without compromising privacy. Enterprise-grade accountability.',
                  handle: 'Innovation #6',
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
            <div className="w-8 h-8 bg-gradient-to-br from-purple-500 to-pink-500 rounded-lg flex items-center justify-center shadow-lg shadow-purple-500/50">
              <span className="text-white font-bold">KB</span>
            </div>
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
