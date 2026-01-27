import { useRef } from 'react'
import Aurora from '../components/Aurora'
import HeroSection from '../components/landing/HeroSection'
import FeaturesSection from '../components/landing/FeaturesSection'
import HowItWorksSection from '../components/landing/HowItWorksSection'
import CTASection from '../components/landing/CTASection'
import Footer from '../components/landing/Footer'
import LandingNavbar from '../components/landing/LandingNavbar'
import ErrorBoundary from '../components/ErrorBoundary'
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
      <ErrorBoundary fallbackMessage="Background animation failed to load">
        <div className="fixed inset-0 z-0">
          <Aurora
            colorStops={["#3A29FF", "#FF94B4", "#FF3232"]}
            blend={0.5}
            amplitude={1.0}
            speed={0.5}
          />
        </div>
      </ErrorBoundary>
      
      {/* Content overlay */}
      <div className="relative z-10" style={{ marginTop: '45px' }}>
        <ErrorBoundary fallbackMessage="Navigation bar failed to load">
          <LandingNavbar onNavigate={handleNavScroll} />
        </ErrorBoundary>
        
        <ErrorBoundary fallbackMessage="Hero section failed to load">
          <HeroSection />
        </ErrorBoundary>
        
        <ErrorBoundary fallbackMessage="Features section failed to load">
          <FeaturesSection ref={featuresRef} />
        </ErrorBoundary>
        
        <ErrorBoundary fallbackMessage="How It Works section failed to load">
          <HowItWorksSection ref={howItWorksRef} />
        </ErrorBoundary>
        
        <ErrorBoundary fallbackMessage="CTA section failed to load">
          <CTASection />
        </ErrorBoundary>
        
        <ErrorBoundary fallbackMessage="Footer failed to load">
          <Footer />
        </ErrorBoundary>
      </div>
    </div>
  )
}

export default LandingPage
