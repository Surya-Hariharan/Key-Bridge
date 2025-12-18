import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { FiShield, FiLock, FiZap, FiArrowRight, FiCheck } from 'react-icons/fi'
import Aurora from '../components/Aurora'
import ChromaGrid from '../components/ChromaGrid'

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
      <nav className="fixed top-0 left-0 right-0 z-50 bg-gray-900/30 backdrop-blur-xl border-b border-gray-800/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center">
              <div className="w-10 h-10 bg-gradient-to-br from-primary-500 to-secondary-500 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-xl">KB</span>
              </div>
              <span className="ml-3 text-2xl font-bold text-white">
                Key-Bridge
              </span>
            </div>
            <div className="flex items-center space-x-4">
              <Link
                to="/login"
                className="text-gray-700 dark:text-gray-300 hover:text-primary-600 dark:hover:text-primary-400 font-medium transition-colors"
              >
                Login
              </Link>
              <Link
                to="/register"
                className="btn btn-primary"
              >
                Get Started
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
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 via-purple-400 to-pink-400">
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
                className="btn btn-primary text-lg px-8 py-3 flex items-center justify-center"
              >
                Start Secure Transfer
                <FiArrowRight className="ml-2" />
              </Link>
              <button className="btn btn-secondary text-lg px-8 py-3">
                Learn More
              </button>
            </div>
          </motion.div>

          {/* Animated illustration placeholder */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            className="mt-20 relative"
          >
            <div className="bg-gradient-to-br from-primary-500 to-secondary-500 rounded-3xl shadow-2xl p-8 max-w-4xl mx-auto">
              <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-xl">
                <div className="grid grid-cols-3 gap-4">
                  {[...Array(6)].map((_, i) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.3 + i * 0.1 }}
                      className="h-24 bg-gradient-to-br from-gray-100 to-gray-200 dark:from-gray-700 dark:to-gray-600 rounded-lg"
                    />
                  ))}
                </div>
              </div>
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
                className="bg-gray-900/40 backdrop-blur-lg border border-gray-800/50 rounded-xl shadow-lg p-6 hover:shadow-2xl hover:bg-gray-900/60 transition-all duration-300"
              >
                <div className="w-16 h-16 bg-gradient-to-br from-primary-500 to-secondary-500 rounded-2xl flex items-center justify-center mb-4">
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
              Three simple steps to secure file transfer
            </p>
          </motion.div>

          <div className="grid md:grid-cols-3 gap-8">
            {[
              { step: 1, title: 'Create Session', desc: 'Enter recipient email and upload your file' },
              { step: 2, title: 'Secure Exchange', desc: 'Keys are exchanged using Diffie-Hellman protocol' },
              { step: 3, title: 'Download', desc: 'Recipient downloads and decrypts the file securely' }
            ].map((item, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, x: -20 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.2 }}
                className="text-center"
              >
                <div className="w-20 h-20 bg-gradient-to-br from-primary-500 to-secondary-500 rounded-full flex items-center justify-center text-white text-3xl font-bold mx-auto mb-4">
                  {item.step}
                </div>
                <h3 className="text-2xl font-bold text-white mb-2">
                  {item.title}
                </h3>
                <p className="text-gray-300">
                  {item.desc}
                </p>
              </motion.div>
            ))}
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
              Security at Every Layer
            </h2>
            <p className="text-xl text-gray-200 max-w-2xl mx-auto">
              Explore our comprehensive security features designed to protect your data
            </p>
          </motion.div>

          <div style={{ height: '600px', position: 'relative' }}>
            <ChromaGrid 
              items={[
                {
                  image: 'https://images.unsplash.com/photo-1639762681485-074b7f938ba0?w=300&h=300&fit=crop',
                  title: 'AES-256-GCM',
                  subtitle: 'Military-Grade Encryption',
                  handle: 'Encryption',
                  borderColor: '#3B82F6',
                  gradient: 'linear-gradient(145deg, #3B82F6, #000)',
                },
                {
                  image: 'https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=300&h=300&fit=crop',
                  title: 'Diffie-Hellman',
                  subtitle: 'Secure Key Exchange',
                  handle: 'Key Exchange',
                  borderColor: '#10B981',
                  gradient: 'linear-gradient(180deg, #10B981, #000)',
                },
                {
                  image: 'https://images.unsplash.com/photo-1614064641938-3bbee52942c7?w=300&h=300&fit=crop',
                  title: 'Zero Knowledge',
                  subtitle: 'Privacy First Design',
                  handle: 'Privacy',
                  borderColor: '#F59E0B',
                  gradient: 'linear-gradient(165deg, #F59E0B, #000)',
                },
                {
                  image: 'https://images.unsplash.com/photo-1563986768609-322da13575f3?w=300&h=300&fit=crop',
                  title: 'MITM Detection',
                  subtitle: 'Attack Prevention',
                  handle: 'Security',
                  borderColor: '#EF4444',
                  gradient: 'linear-gradient(195deg, #EF4444, #000)',
                },
                {
                  image: 'https://images.unsplash.com/photo-1633265486064-086b219458ec?w=300&h=300&fit=crop',
                  title: 'Session Control',
                  subtitle: 'Full Session Management',
                  handle: 'Management',
                  borderColor: '#8B5CF6',
                  gradient: 'linear-gradient(225deg, #8B5CF6, #000)',
                },
                {
                  image: 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=300&h=300&fit=crop',
                  title: 'Audit Logs',
                  subtitle: 'Complete Traceability',
                  handle: 'Compliance',
                  borderColor: '#06B6D4',
                  gradient: 'linear-gradient(135deg, #06B6D4, #000)',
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
          <p className="text-xl text-primary-100 mb-8">
            Join thousands of users who trust Key-Bridge for secure file transfers
          </p>
          <Link
            to="/register"
            className="inline-flex items-center px-8 py-4 bg-white text-primary-600 rounded-lg font-bold text-lg hover:bg-gray-100 transition-colors shadow-xl"
          >
            Get Started Free
            <FiArrowRight className="ml-2" />
          </Link>
        </motion.div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900/50 backdrop-blur-sm text-gray-400 py-12 px-4 sm:px-6 lg:px-8 border-t border-gray-800">
        <div className="max-w-7xl mx-auto text-center">
          <div className="flex items-center justify-center mb-4">
            <div className="w-8 h-8 bg-gradient-to-br from-primary-500 to-secondary-500 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold">KB</span>
            </div>
            <span className="ml-3 text-xl font-bold text-white">Key-Bridge</span>
          </div>
          <p className="mb-4">
            Secure file transfer with end-to-end encryption
          </p>
          <p className="text-sm">
            © 2025 Key-Bridge. All rights reserved.
          </p>
        </div>
      </footer>
      </div>
    </div>
  )
}

export default LandingPage
