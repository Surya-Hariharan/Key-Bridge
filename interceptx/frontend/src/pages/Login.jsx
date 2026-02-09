import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { login } from '../services/auth';
import HyperspeedBackground from '../components/HyperspeedBackground';
import InterceptXLogo from '../components/InterceptXLogo';

const Login = () => {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [shake, setShake] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    console.log('🔐 Login form submitted');
    console.log('Username:', username);
    console.log('Password length:', password.length);

    try {
      if (!username || !password) {
        setError('Username and password are required');
        setLoading(false);
        return;
      }

      console.log('Calling login service...');
      const result = await login(username, password);
      console.log('Login result:', result);

      if (result.success) {
        console.log('✅ Login successful, navigating to home...');
        // Success animation
        document.body.style.opacity = '0';
        setTimeout(() => {
          navigate('/home');
          document.body.style.opacity = '1';
        }, 600);
      } else {
        console.error('❌ Login failed:', result.error);
        setError(result.error || 'Login failed');
        setShake(true);
        setTimeout(() => setShake(false), 500);
        setLoading(false);
      }
    } catch (err) {
      console.error('❌ Login exception:', err);
      setError('An unexpected error occurred. Please try again.');
      setShake(true);
      setTimeout(() => setShake(false), 500);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 overflow-hidden">
      <HyperspeedBackground verdict="ok" />
      
      <div
        className={`w-full max-w-md transition-all duration-500 ${
          shake ? 'animate-shake' : ''
        }`}
      >
        {/* Glass panel */}
        <div className="relative backdrop-blur-2xl bg-white/5 border border-cyan-500/20 rounded-3xl shadow-2xl shadow-cyan-500/10 p-12">
          {/* Inner glow */}
          <div className="absolute inset-0 rounded-3xl bg-gradient-to-br from-cyan-500/10 via-transparent to-transparent pointer-events-none" />
          
          <div className="relative">
            {/* Logo */}
            <div className="flex items-center justify-center mb-8">
              <InterceptXLogo className="w-20 h-20" variant="default" />
            </div>

            {/* Title */}
            <h1 className="text-3xl font-bold font-mono text-center text-cyan-400 tracking-wider mb-2">
              INTERCEPTX
            </h1>
            <p className="text-center text-gray-500 text-sm font-semibold mb-8 tracking-widest">
              ACCESS CONTROL
            </p>

            {/* Form */}
            <form onSubmit={handleSubmit} className="space-y-6">
              <div>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="USERNAME"
                  className={`w-full bg-black/30 border ${
                    error ? 'border-red-500/50' : 'border-cyan-500/20'
                  } rounded-xl px-6 py-4 text-gray-300 placeholder-gray-600 focus:outline-none focus:border-cyan-500/50 focus:shadow-lg focus:shadow-cyan-500/10 transition-all duration-300 font-mono text-sm tracking-wider font-semibold`}
                  disabled={loading}
                  autoComplete="off"
                />
              </div>

              <div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="PASSWORD"
                  className={`w-full bg-black/30 border ${
                    error ? 'border-red-500/50' : 'border-cyan-500/20'
                  } rounded-xl px-6 py-4 text-gray-300 placeholder-gray-600 focus:outline-none focus:border-cyan-500/50 focus:shadow-lg focus:shadow-cyan-500/10 transition-all duration-300 font-mono text-sm tracking-wider font-semibold`}
                  disabled={loading}
                />
              </div>

              {error && (
                <div className="text-red-400 text-sm text-center font-mono font-bold border-b border-red-500/30 pb-2">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-cyan-500/10 border border-cyan-500/30 rounded-xl px-6 py-4 text-cyan-400 hover:bg-cyan-500/20 hover:border-cyan-500/50 focus:outline-none transition-all duration-300 font-mono text-sm tracking-widest font-bold disabled:opacity-50 active:translate-y-px"
              >
                {loading ? 'AUTHENTICATING...' : 'ACCESS'}
              </button>
            </form>

            {/* Footer note */}
            <p className="text-center text-gray-600 text-xs mt-8 tracking-wide font-semibold">
              Unauthorized access is logged.
            </p>
          </div>
        </div>

        {/* Demo credentials hint */}
        <div className="mt-6 text-center text-gray-700 text-xs font-mono font-semibold">
          Demo: admin / secure123
        </div>
      </div>

      <style jsx>{`
        @keyframes shake {
          0%, 100% { transform: translateX(0); }
          25% { transform: translateX(-8px); }
          75% { transform: translateX(8px); }
        }
        .animate-shake {
          animation: shake 0.4s ease-in-out;
        }
        body {
          transition: opacity 0.6s ease-in-out;
        }
      `}</style>
    </div>
  );
};

export default Login;
