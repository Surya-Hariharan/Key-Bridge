import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import AppRouter from './AppRouter.jsx'
import './global.css'
import './activity-heartbeat.js'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <AppRouter />
      <Toaster 
        position="top-center"
        toastOptions={{
          duration: 5000,
          style: {
            background: '#1F2937',
            color: '#fff',
            padding: '16px 24px',
            fontSize: '15px',
            fontWeight: '600',
            borderRadius: '12px',
            border: '2px solid',
            maxWidth: '500px',
            zIndex: 9999,
          },
          success: {
            duration: 3000,
            style: {
              borderColor: '#10b981',
              background: '#064E3B',
              color: '#D1FAE5',
            },
            iconTheme: {
              primary: '#10b981',
              secondary: '#fff',
            },
          },
          error: {
            duration: 6000,
            style: {
              borderColor: '#DC2626',
              background: '#991B1B',
              color: '#FEE2E2',
            },
            iconTheme: {
              primary: '#ef4444',
              secondary: '#fff',
            },
          },
        }}
      />
    </BrowserRouter>
  </React.StrictMode>,
)
