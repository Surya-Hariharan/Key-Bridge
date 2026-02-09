import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { isAuthenticated } from './services/auth';
import ErrorBoundary from './components/ErrorBoundary';
import LoadingScreen from './components/LoadingScreen';
import Login from './pages/Login';
import Home from './pages/Home';
import Intercept from './pages/Intercept';
import Dashboard from './pages/Dashboard';
import KeyBridge from './pages/KeyBridge';

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  return isAuthenticated() ? children : <Navigate to="/login" replace />;
};

function App() {
  const [loading, setLoading] = useState(true);
  const [isOnline, setIsOnline] = useState(navigator.onLine);

  useEffect(() => {
    // Initial loading simulation
    const timer = setTimeout(() => {
      setLoading(false);
    }, 2000);

    // Online/Offline detection
    const handleOnline = () => {
      setIsOnline(true);
      setLoading(false);
    };
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      clearTimeout(timer);
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  // Show loading screen on initial load or when offline
  if (loading || !isOnline) {
    return <LoadingScreen />;
  }

  return (
    <ErrorBoundary>
      <Router>
        <Routes>
        {/* Public route */}
        <Route path="/login" element={<Login />} />
        
        {/* Protected routes */}
        <Route path="/home" element={
          <ProtectedRoute>
            <Home />
          </ProtectedRoute>
        } />
        <Route path="/intercept" element={
          <ProtectedRoute>
            <Intercept />
          </ProtectedRoute>
        } />
        <Route path="/dashboard" element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        } />
        <Route path="/keybridge" element={
          <ProtectedRoute>
            <KeyBridge />
          </ProtectedRoute>
        } />
        
        {/* Default redirect */}
        <Route path="/" element={
          isAuthenticated() ? <Navigate to="/home" replace /> : <Navigate to="/login" replace />
        } />
        
        {/* Catch all - redirect to login or home */}
        <Route path="*" element={
          isAuthenticated() ? <Navigate to="/home" replace /> : <Navigate to="/login" replace />
        } />
        </Routes>
      </Router>
    </ErrorBoundary>
  );
}

export default App;
