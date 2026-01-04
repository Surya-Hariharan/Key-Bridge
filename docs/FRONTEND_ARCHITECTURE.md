# ⚛️ KeyBridge Frontend Architecture

<div align="center">

```ascii
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║        🎨 MODERN REACT FRONTEND WITH TAILWIND CSS 🎨         ║
║                                                               ║
║     Vite | React Router | Framer Motion | Zustand             ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

[![React](https://img.shields.io/badge/React-18.2-blue?style=for-the-badge&logo=react)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-5.0-purple?style=for-the-badge&logo=vite)](https://vitejs.dev)
[![Tailwind](https://img.shields.io/badge/TailwindCSS-3.4-cyan?style=for-the-badge&logo=tailwindcss)](https://tailwindcss.com)

</div>

---

## 🏗️ Architecture Overview

KeyBridge frontend is a **single-page application (SPA)** built with React, featuring modern UI/UX with smooth animations, responsive design, and real-time updates.

```mermaid
graph TB
    subgraph "🎨 Presentation Layer"
        A[Components]
        B[Pages]
        C[Layouts]
    end
    
    subgraph "🔄 State Management"
        D[Zustand Store]
        E[React Query Cache]
        F[Local Storage]
    end
    
    subgraph "🌐 API Layer"
        G[API Service]
        H[Auth Interceptor]
        I[Error Handler]
    end
    
    subgraph "🎭 UI/UX Layer"
        J[Framer Motion]
        K[Tailwind CSS]
        L[Custom Animations]
    end
    
    subgraph "🔐 Security Layer"
        M[JWT Storage]
        N[Route Guards]
        O[CSRF Protection]
    end
    
    subgraph "📱 Utilities"
        P[Date Formatting]
        Q[File Validators]
        R[API Utils]
    end
    
    B --> A
    B --> C
    A --> D
    A --> E
    G --> H
    G --> I
    A --> G
    A --> J
    A --> K
    H --> M
    B --> N
    A --> P
    A --> Q
    
    style A fill:#61dafb
    style D fill:#764abc
    style G fill:#ff6b6b
    style J fill:#ffd43b
    style M fill:#51cf66
```

---

## 📁 Project Structure

```
frontend/
├── 📄 index.html              # HTML entry point
├── 📦 package.json            # Dependencies
├── ⚙️ vite.config.js          # Vite configuration
├── 🎨 tailwind.config.js      # Tailwind configuration
├── 📝 postcss.config.js       # PostCSS configuration
│
└── 📂 src/
    ├── 🚀 main.jsx            # Application entry
    ├── 🎯 App.jsx             # Root component & routing
    ├── 💅 index.css           # Global styles
    │
    ├── 📄 pages/              # Page components
    │   ├── Home.jsx           # Landing page
    │   ├── Login.jsx          # Login page
    │   ├── Register.jsx       # Registration page
    │   ├── Dashboard.jsx      # User dashboard
    │   ├── CreateSession.jsx  # Create new session
    │   ├── JoinSession.jsx    # Join existing session
    │   ├── SessionDetail.jsx  # Session detail view
    │   └── AdminDashboard.jsx # Admin panel
    │
    ├── 🧩 components/         # Reusable components
    │   ├── AnimatedNavbar.jsx # Navigation bar
    │   ├── SessionCard.jsx    # Session card
    │   ├── FileUpload.jsx     # File upload component
    │   ├── StatsCard.jsx      # Statistics card
    │   ├── AdminRoute.jsx     # Admin route guard
    │   ├── Aurora.jsx         # Aurora background
    │   ├── ChromaGrid.jsx     # Animated grid background
    │   └── ...                # 30+ components
    │
    ├── 🔐 services/           # API services
    │   ├── api.js             # Base API client
    │   ├── auth.js            # Auth API calls
    │   ├── session.js         # Session API calls
    │   └── admin.js           # Admin API calls
    │
    ├── 🗃️ store/              # State management
    │   └── authStore.js       # Zustand auth store
    │
    └── 🛠️ lib/                # Utilities
        └── utils.js           # Helper functions
```

---

## 🎯 Core Technologies

### ⚛️ **React 18**

Modern React with hooks, suspense, and concurrent features:

```jsx
import { useState, useEffect, useCallback } from 'react';

function Dashboard() {
    const [sessions, setSessions] = useState([]);
    const [loading, setLoading] = useState(true);
    
    useEffect(() => {
        fetchSessions();
    }, []);
    
    const fetchSessions = useCallback(async () => {
        const data = await sessionAPI.getMySessions();
        setSessions(data);
        setLoading(false);
    }, []);
    
    return (
        <div className="dashboard">
            {loading ? <Skeleton /> : <SessionList sessions={sessions} />}
        </div>
    );
}
```

### 🎨 **Tailwind CSS**

Utility-first CSS framework for rapid UI development:

```jsx
<div className="
    bg-gradient-to-br from-blue-50 to-cyan-100
    rounded-xl shadow-2xl border border-cyan-200
    p-6 hover:shadow-3xl transition-all duration-300
    transform hover:scale-105
">
    <h2 className="text-2xl font-bold text-gray-800 mb-4">
        Active Sessions
    </h2>
</div>
```

**Tailwind Configuration:**
```js
module.exports = {
    content: ['./src/**/*.{js,jsx}'],
    theme: {
        extend: {
            colors: {
                primary: '#0ea5e9',   // Cyan
                secondary: '#3b82f6', // Blue
            },
            animation: {
                'fade-in': 'fadeIn 0.5s ease-in',
                'slide-up': 'slideUp 0.3s ease-out',
            }
        }
    }
}
```

### ⚡ **Vite**

Next-generation frontend tooling with lightning-fast HMR:

```js
// vite.config.js
export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:5000',
                changeOrigin: true
            }
        }
    }
})
```

### 🎭 **Framer Motion**

Production-ready motion library for React:

```jsx
import { motion } from 'framer-motion';

<motion.div
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    exit={{ opacity: 0, y: -20 }}
    transition={{ duration: 0.3 }}
    whileHover={{ scale: 1.05 }}
>
    <SessionCard session={session} />
</motion.div>
```

---

## 🔄 State Management

### 🗃️ **Zustand Store**

Lightweight state management for authentication:

```javascript
import create from 'zustand';
import { persist } from 'zustand/middleware';

const useAuthStore = create(
    persist(
        (set, get) => ({
            // State
            user: null,
            token: null,
            isAuthenticated: false,
            
            // Actions
            login: (userData, authToken) => {
                set({
                    user: userData,
                    token: authToken,
                    isAuthenticated: true
                });
                localStorage.setItem('token', authToken);
            },
            
            logout: () => {
                set({
                    user: null,
                    token: null,
                    isAuthenticated: false
                });
                localStorage.removeItem('token');
            },
            
            updateUser: (userData) => {
                set({ user: userData });
            }
        }),
        {
            name: 'auth-storage',
            getStorage: () => localStorage
        }
    )
);

export default useAuthStore;
```

**Usage in Components:**
```jsx
import useAuthStore from './store/authStore';

function Profile() {
    const { user, logout } = useAuthStore();
    
    return (
        <div>
            <h1>Welcome, {user?.email}</h1>
            <button onClick={logout}>Logout</button>
        </div>
    );
}
```

---

## 🌐 API Integration

### 📡 **API Service Layer**

Centralized API client with interceptors:

```javascript
// services/api.js
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

const apiClient = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json'
    },
    withCredentials: true
});

// Request interceptor - Add JWT token
apiClient.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('token');
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

// Response interceptor - Handle errors
apiClient.interceptors.response.use(
    (response) => response.data,
    (error) => {
        if (error.response?.status === 401) {
            // Unauthorized - logout user
            useAuthStore.getState().logout();
            window.location.href = '/login';
        }
        return Promise.reject(error);
    }
);

export default apiClient;
```

### 🔐 **Auth Service**

```javascript
// services/auth.js
import apiClient from './api';

export const authAPI = {
    register: async (email, password) => {
        return await apiClient.post('/auth/register', { email, password });
    },
    
    verifyOTP: async (email, otp) => {
        return await apiClient.post('/auth/verify-otp', { email, otp });
    },
    
    login: async (email, password) => {
        return await apiClient.post('/auth/login', { email, password });
    },
    
    logout: async () => {
        return await apiClient.post('/auth/logout');
    },
    
    getMe: async () => {
        return await apiClient.get('/auth/me');
    }
};
```

### 📨 **Session Service**

```javascript
// services/session.js
import apiClient from './api';

export const sessionAPI = {
    createSession: async (receiverEmail, files, approach = 'oob') => {
        const formData = new FormData();
        formData.append('receiver_email', receiverEmail);
        formData.append('approach', approach);
        
        files.forEach((file) => {
            formData.append('files', file);
        });
        
        return await apiClient.post('/sessions/create', formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
        });
    },
    
    joinSession: async (sessionId, keyShare) => {
        return await apiClient.post('/sessions/join', {
            session_id: sessionId,
            key_share: keyShare
        });
    },
    
    getMySessions: async () => {
        return await apiClient.get('/sessions/my-sessions');
    },
    
    getSessionDetails: async (sessionId) => {
        return await apiClient.get(`/sessions/${sessionId}`);
    },
    
    completeSession: async (sessionId) => {
        return await apiClient.put(`/sessions/${sessionId}/complete`);
    },
    
    downloadFile: async (fileId) => {
        return await apiClient.get(`/files/${fileId}/download`, {
            responseType: 'blob'
        });
    }
};
```

---

## 🎨 Key Components

### 🧭 **Animated Navbar**

```jsx
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import useAuthStore from '../store/authStore';

function AnimatedNavbar() {
    const { isAuthenticated, user, logout } = useAuthStore();
    
    return (
        <motion.nav
            initial={{ y: -100 }}
            animate={{ y: 0 }}
            className="bg-white shadow-lg sticky top-0 z-50"
        >
            <div className="container mx-auto px-4 py-4 flex justify-between items-center">
                <Link to="/" className="text-2xl font-bold text-cyan-600">
                    🔐 KeyBridge
                </Link>
                
                <div className="flex gap-4">
                    {isAuthenticated ? (
                        <>
                            <Link to="/dashboard">Dashboard</Link>
                            <Link to="/create-session">New Session</Link>
                            {user?.is_admin && (
                                <Link to="/admin">Admin</Link>
                            )}
                            <button onClick={logout}>Logout</button>
                        </>
                    ) : (
                        <>
                            <Link to="/login">Login</Link>
                            <Link to="/register">Register</Link>
                        </>
                    )}
                </div>
            </div>
        </motion.nav>
    );
}
```

### 🎴 **Session Card**

```jsx
import { motion } from 'framer-motion';
import { useState } from 'react';

function SessionCard({ session, onComplete, onDelete }) {
    const [loading, setLoading] = useState(false);
    
    const handleComplete = async () => {
        setLoading(true);
        await onComplete(session.id);
        setLoading(false);
    };
    
    const statusColors = {
        PENDING: 'bg-yellow-100 text-yellow-800',
        ACTIVE: 'bg-green-100 text-green-800',
        COMPLETED: 'bg-blue-100 text-blue-800',
        EXPIRED: 'bg-red-100 text-red-800'
    };
    
    return (
        <motion.div
            layout
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.9 }}
            whileHover={{ scale: 1.02 }}
            className="bg-white rounded-xl shadow-lg p-6 border border-gray-200"
        >
            {/* Header */}
            <div className="flex justify-between items-start mb-4">
                <div>
                    <h3 className="text-xl font-bold text-gray-800">
                        Session #{session.id.slice(0, 8)}
                    </h3>
                    <p className="text-gray-600 text-sm">
                        {session.sender_email} → {session.receiver_email}
                    </p>
                </div>
                
                <span className={`px-3 py-1 rounded-full text-sm font-semibold ${statusColors[session.status]}`}>
                    {session.status}
                </span>
            </div>
            
            {/* Stats */}
            <div className="grid grid-cols-2 gap-4 mb-4">
                <div className="bg-gray-50 rounded-lg p-3">
                    <p className="text-gray-500 text-xs">Files</p>
                    <p className="text-2xl font-bold text-gray-800">
                        {session.file_count}
                    </p>
                </div>
                
                <div className="bg-gray-50 rounded-lg p-3">
                    <p className="text-gray-500 text-xs">Size</p>
                    <p className="text-2xl font-bold text-gray-800">
                        {formatFileSize(session.total_size)}
                    </p>
                </div>
            </div>
            
            {/* Actions */}
            <div className="flex gap-2">
                <Link
                    to={`/sessions/${session.id}`}
                    className="flex-1 bg-cyan-600 text-white py-2 rounded-lg text-center hover:bg-cyan-700"
                >
                    View Details
                </Link>
                
                {session.status === 'ACTIVE' && (
                    <button
                        onClick={handleComplete}
                        disabled={loading}
                        className="flex-1 bg-green-600 text-white py-2 rounded-lg hover:bg-green-700 disabled:opacity-50"
                    >
                        {loading ? 'Processing...' : 'Complete'}
                    </button>
                )}
            </div>
        </motion.div>
    );
}
```

### 📁 **File Upload Component**

```jsx
import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';

function FileUpload({ onFilesSelected, maxSize = 100 * 1024 * 1024 }) {
    const [files, setFiles] = useState([]);
    const [error, setError] = useState(null);
    
    const onDrop = useCallback((acceptedFiles, rejectedFiles) => {
        if (rejectedFiles.length > 0) {
            setError('Some files were rejected. Check file size and type.');
            return;
        }
        
        setFiles(acceptedFiles);
        onFilesSelected(acceptedFiles);
        setError(null);
    }, [onFilesSelected]);
    
    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        maxSize,
        multiple: true
    });
    
    return (
        <div>
            <div
                {...getRootProps()}
                className={`
                    border-2 border-dashed rounded-xl p-12 text-center cursor-pointer
                    transition-all duration-300
                    ${isDragActive 
                        ? 'border-cyan-500 bg-cyan-50' 
                        : 'border-gray-300 hover:border-cyan-400'
                    }
                `}
            >
                <input {...getInputProps()} />
                
                <div className="text-6xl mb-4">📁</div>
                
                {isDragActive ? (
                    <p className="text-cyan-600 font-semibold">
                        Drop files here...
                    </p>
                ) : (
                    <div>
                        <p className="text-gray-700 font-semibold mb-2">
                            Drag & drop files here
                        </p>
                        <p className="text-gray-500 text-sm">
                            or click to select files
                        </p>
                    </div>
                )}
            </div>
            
            {error && (
                <p className="text-red-600 text-sm mt-2">{error}</p>
            )}
            
            {/* File List */}
            {files.length > 0 && (
                <div className="mt-4 space-y-2">
                    <h4 className="font-semibold text-gray-700">
                        Selected Files ({files.length})
                    </h4>
                    {files.map((file, index) => (
                        <div key={index} className="flex justify-between items-center bg-gray-50 p-3 rounded-lg">
                            <span className="text-sm text-gray-700">{file.name}</span>
                            <span className="text-xs text-gray-500">
                                {formatFileSize(file.size)}
                            </span>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
```

---

## 🎭 Animations & Effects

### 🌌 **Aurora Background**

```jsx
// components/Aurora.jsx
import './Aurora.css';

function Aurora() {
    return (
        <div className="aurora-container">
            <div className="aurora"></div>
            <div className="aurora aurora-2"></div>
        </div>
    );
}
```

```css
/* Aurora.css */
.aurora-container {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    z-index: -1;
    overflow: hidden;
    background: linear-gradient(135deg, #0ea5e9 0%, #3b82f6 100%);
}

.aurora {
    position: absolute;
    width: 200%;
    height: 200%;
    background: radial-gradient(
        ellipse at center,
        rgba(14, 165, 233, 0.3) 0%,
        transparent 70%
    );
    animation: aurora-move 20s ease-in-out infinite;
}

@keyframes aurora-move {
    0%, 100% {
        transform: translate(-10%, -10%) rotate(0deg);
    }
    50% {
        transform: translate(10%, 10%) rotate(180deg);
    }
}
```

### 🎨 **Page Transitions**

```jsx
import { motion, AnimatePresence } from 'framer-motion';
import { useLocation } from 'react-router-dom';

function App() {
    const location = useLocation();
    
    return (
        <AnimatePresence mode="wait">
            <motion.div
                key={location.pathname}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                transition={{ duration: 0.3 }}
            >
                <Routes location={location}>
                    <Route path="/" element={<Home />} />
                    <Route path="/dashboard" element={<Dashboard />} />
                    {/* ... */}
                </Routes>
            </motion.div>
        </AnimatePresence>
    );
}
```

---

## 🔒 Security Features

### 🛡️ **Protected Routes**

```jsx
import { Navigate } from 'react-router-dom';
import useAuthStore from '../store/authStore';

function ProtectedRoute({ children }) {
    const { isAuthenticated } = useAuthStore();
    
    if (!isAuthenticated) {
        return <Navigate to="/login" replace />;
    }
    
    return children;
}

// Usage
<Route 
    path="/dashboard" 
    element={
        <ProtectedRoute>
            <Dashboard />
        </ProtectedRoute>
    } 
/>
```

### 👑 **Admin Routes**

```jsx
function AdminRoute({ children }) {
    const { user, isAuthenticated } = useAuthStore();
    
    if (!isAuthenticated) {
        return <Navigate to="/login" replace />;
    }
    
    if (!user?.is_admin) {
        return <Navigate to="/dashboard" replace />;
    }
    
    return children;
}
```

### 🔐 **JWT Token Management**

```javascript
// Automatic token refresh
const refreshToken = async () => {
    try {
        const response = await authAPI.refresh();
        const { token } = response;
        useAuthStore.getState().login(user, token);
    } catch (error) {
        useAuthStore.getState().logout();
    }
};

// Refresh token every 20 minutes
setInterval(refreshToken, 20 * 60 * 1000);
```

---

## 📱 Responsive Design

### 📐 **Breakpoints**

```jsx
// Mobile-first approach
<div className="
    grid grid-cols-1           /* Mobile */
    md:grid-cols-2             /* Tablet */
    lg:grid-cols-3             /* Desktop */
    gap-4
">
    {sessions.map(session => (
        <SessionCard key={session.id} session={session} />
    ))}
</div>
```

### 🎨 **Mobile Navigation**

```jsx
function MobileMenu() {
    const [isOpen, setIsOpen] = useState(false);
    
    return (
        <div className="md:hidden">
            <button onClick={() => setIsOpen(!isOpen)}>
                ☰
            </button>
            
            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ x: '100%' }}
                        animate={{ x: 0 }}
                        exit={{ x: '100%' }}
                        className="fixed right-0 top-0 h-full w-64 bg-white shadow-2xl"
                    >
                        {/* Menu items */}
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
}
```

---

## 🚀 Build & Deployment

### 🔨 **Build for Production**

```bash
npm run build
```

**Output:**
```
dist/
├── index.html
├── assets/
│   ├── index-[hash].js       # Main bundle
│   ├── index-[hash].css      # Styles
│   └── vendor-[hash].js      # Dependencies
└── favicon.ico
```

### 🌐 **Environment Variables**

```env
# .env.production
VITE_API_URL=https://api.keybridge.app
VITE_APP_NAME=KeyBridge
VITE_MAX_FILE_SIZE=104857600
```

---

## 🎯 Best Practices

### ✅ DO's

- ✅ Use React hooks for state and effects
- ✅ Memoize expensive computations with `useMemo`
- ✅ Debounce API calls to prevent spam
- ✅ Lazy load routes for better performance
- ✅ Use Tailwind utilities instead of custom CSS
- ✅ Implement loading and error states
- ✅ Add accessibility attributes (ARIA)
- ✅ Validate forms on client-side
- ✅ Use environment variables for configs
- ✅ Test components with Vitest/React Testing Library

### ❌ DON'Ts

- ❌ Don't store sensitive data in localStorage
- ❌ Avoid inline styles (use Tailwind)
- ❌ Don't fetch data in render functions
- ❌ Never trust user input
- ❌ Avoid deep component nesting
- ❌ Don't create new objects/functions in render
- ❌ Never commit API keys or secrets

---

## 📦 Dependencies

```json
{
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "framer-motion": "^10.16.0",
    "zustand": "^4.4.7",
    "axios": "^1.6.0",
    "react-dropzone": "^14.2.3",
    "date-fns": "^2.30.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.2.0",
    "vite": "^5.0.0",
    "tailwindcss": "^3.4.0",
    "postcss": "^8.4.32",
    "autoprefixer": "^10.4.16"
  }
}
```

---

## 🔗 Resources

- ⚛️ [React Documentation](https://react.dev)
- 🎨 [Tailwind CSS](https://tailwindcss.com)
- ⚡ [Vite Guide](https://vitejs.dev/guide/)
- 🎭 [Framer Motion](https://www.framer.com/motion/)
- 🗺️ [React Router](https://reactrouter.com/)

---

<div align="center">

**🎨 Frontend Architecture Complete!**

Built with ⚛️ React | Styled with 🎨 Tailwind | Animated with 🎭 Framer Motion

</div>
