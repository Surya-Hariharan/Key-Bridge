import { useCallback } from 'react'

/**
 * Custom hook for smooth scrolling to sections with offset
 * @param {number} offset - Offset from top in pixels (default: 100)
 * @returns {function} scrollToSection - Function to scroll to a ref
 */
export const useSmoothScroll = (offset = 100) => {
  const scrollToSection = useCallback((ref) => {
    if (ref && ref.current) {
      const elementPosition = ref.current.getBoundingClientRect().top + window.pageYOffset
      window.scrollTo({ 
        top: elementPosition - offset, 
        behavior: 'smooth' 
      })
    }
  }, [offset])

  return scrollToSection
}
