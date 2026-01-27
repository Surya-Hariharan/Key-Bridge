import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { FiArrowRight } from 'react-icons/fi'
import { memo } from 'react'

const CTASection = memo(() => {
  return (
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
          aria-label="Get started with Key-Bridge for free"
        >
          Get Started Free
          <FiArrowRight className="ml-2" aria-hidden="true" />
        </Link>
      </motion.div>
    </section>
  )
})

CTASection.displayName = 'CTASection'

export default CTASection
