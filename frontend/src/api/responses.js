import toast from 'react-hot-toast'

// UTILITY FUNCTIONS
// ============================================

/**
 * Download file from blob
 * @param {Blob} blob - File blob
 * @param {string} filename - Filename for download
 */
export const downloadFile = (blob, filename) => {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', filename)
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}

/**
 * Handle API errors with toast notifications
 * @param {Error} error - Axios error object
 * @param {string} defaultMessage - Default error message
 */
export const handleApiError = (error, defaultMessage = 'An error occurred') => {
  if (error.response) {
    // Server responded with error
    const message = error.response.data?.error || error.response.data?.message || defaultMessage
    toast.error(message)
    console.error('API Error:', error.response.status)
  } else if (error.request) {
    // Request made but no response
    toast.error('No response from server. Please check your connection.')
    console.error('Network Error')
  } else {
    // Something else happened
    toast.error(defaultMessage)
    console.error('Request failed')
  }
}
