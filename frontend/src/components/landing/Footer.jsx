import Logo from '../Logo'
import { memo } from 'react'

const Footer = memo(() => {
  return (
    <footer className="bg-gray-950/60 backdrop-blur-xl text-gray-400 py-12 px-4 sm:px-6 lg:px-8 border-t border-purple-500/20">
      <div className="max-w-7xl mx-auto text-center">
        <div className="flex items-center justify-center mb-4">
          <Logo size="small" />
          <span className="ml-3 text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
            Key-Bridge
          </span>
        </div>
        <p className="mb-4 text-gray-300">
          Secure file transfer with end-to-end encryption
        </p>
        <p className="text-sm text-gray-400">
          © 2025 Key-Bridge. All rights reserved.
        </p>
      </div>
    </footer>
  )
})

Footer.displayName = 'Footer'

export default Footer
