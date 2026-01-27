import { useRef } from 'react'
import Aurora from '../components/Aurora'
import HeroSection from '../components/landing/HeroSection'
import FeaturesSection from '../components/landing/FeaturesSection'
import HowItWorksSection from '../components/landing/HowItWorksSection'
import CTASection from '../components/landing/CTASection'
import Footer from '../components/landing/Footer'
import LandingNavbar from '../components/landing/LandingNavbar'
import { useSmoothScroll } from '../hooks/useSmoothScroll'

const LandingPage = () => {
  const featuresRef = useRef(null)
  const howItWorksRef = useRef(null)
  const scrollToSection = useSmoothScroll(100)

  const handleNavScroll = (section) => {
    if (section === "features") {
      scrollToSection(featuresRef)
    }
    if (section === "how-it-works") {
      scrollToSection(howItWorksRef)
    }
  }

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
        <LandingNavbar onNavigate={handleNavScroll} />
        <HeroSection />
        <FeaturesSection ref={featuresRef} />
        <HowItWorksSection ref={howItWorksRef} />
        <CTASection />
        <Footer />
      </div>
    </div>
  )
}

export default LandingPage
