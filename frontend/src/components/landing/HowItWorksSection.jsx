import { forwardRef } from 'react'
import { motion } from 'framer-motion'
import ChromaGrid from '../ChromaGrid'
import { howItWorksSteps } from '../../constants/landingPageData'

const HowItWorksSection = forwardRef((props, ref) => {
  return (
    <section ref={ref} id="how-it-works" className="py-20 px-4 sm:px-6 lg:px-8">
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
            items={howItWorksSteps}
            radius={300}
            damping={0.45}
            fadeOut={0.6}
            ease="power3.out"
          />
        </div>
      </div>
    </section>
  )
})

HowItWorksSection.displayName = 'HowItWorksSection'

export default HowItWorksSection
