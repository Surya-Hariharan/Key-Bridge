import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { FiArrowRight } from 'react-icons/fi'
import { memo } from 'react'

const HeroSection = memo(() => {
  return (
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
              aria-label="Start secure file transfer"
            >
              Start Secure Transfer
              <FiArrowRight className="ml-2" aria-hidden="true" />
            </Link>
            <button 
              className="text-lg px-8 py-3 border border-purple-500/30 text-white rounded-lg hover:bg-purple-500/10 transition-all font-medium"
              aria-label="Learn more about Key-Bridge"
            >
              Learn More
            </button>
          </div>
        </motion.div>
      </div>
    </section>
  )
})

HeroSection.displayName = 'HeroSection'

export default HeroSection
