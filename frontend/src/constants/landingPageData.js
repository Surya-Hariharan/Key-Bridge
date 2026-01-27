import { FiShield, FiLock, FiZap } from 'react-icons/fi'

export const features = [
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

export const howItWorksSteps = [
  {
    title: 'Step 1',
    subtitle: 'Create Session',
    handle: 'Enter recipient email and set file expiration time. Upload file with drag-and-drop (up to 100MB).',
    borderColor: '#8B5CF6',
    gradient: 'linear-gradient(145deg, #8B5CF6, #000)',
  },
  {
    title: 'Step 2',
    subtitle: 'Diffie-Hellman Key Exchange',
    handle: 'Automatic 2048-bit key generation establishes shared secret. No keys transmitted over network.',
    borderColor: '#EC4899',
    gradient: 'linear-gradient(180deg, #EC4899, #000)',
  },
  {
    title: 'Step 3',
    subtitle: 'Client-Side Encryption',
    handle: 'File encrypted in your browser using AES-256-GCM. Server never sees plaintext. Zero-knowledge.',
    borderColor: '#A78BFA',
    gradient: 'linear-gradient(165deg, #A78BFA, #000)',
  },
  {
    title: 'Step 4',
    subtitle: 'Secure Upload',
    handle: 'Encrypted file transferred via TLS 1.3. Progress tracking with pause/resume support.',
    borderColor: '#F472B6',
    gradient: 'linear-gradient(195deg, #F472B6, #000)',
  },
  {
    title: 'Step 5',
    subtitle: 'OOB Token Delivery',
    handle: 'Recipient receives secure email with authentication token. One-time access link included.',
    borderColor: '#C084FC',
    gradient: 'linear-gradient(225deg, #C084FC, #000)',
  },
  {
    title: 'Step 6',
    subtitle: 'Decrypt & Download',
    handle: 'Recipient authenticates and downloads. File decrypted client-side. Session auto-expires.',
    borderColor: '#E879F9',
    gradient: 'linear-gradient(135deg, #E879F9, #000)',
  }
]
