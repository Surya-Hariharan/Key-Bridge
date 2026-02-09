import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import HyperspeedBackground from '../components/HyperspeedBackground';
import GlassNavbar from '../components/GlassNavbar';
import Footer from '../components/Footer';
import { isAuthenticated } from '../services/auth';
import api from '../services/api';

const Intercept = () => {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated()) {
      navigate('/login');
      return;
    }

    fetchSessions();
    const interval = setInterval(fetchSessions, 5000);
    return () => clearInterval(interval);
  }, [navigate]);

  const fetchSessions = async () => {
    try {
      const response = await api.get('/api/v1/sessions');
      setSessions(Array.isArray(response.data) ? response.data : []);
    } catch (error) {
      console.error('Failed to fetch sessions:', error);
      setSessions([]);
    } finally {
      setLoading(false);
    }
  };

  const getVerdictColor = (verdict) => {
    if (verdict === 'compromised') return 'red';
    if (verdict === 'suspicious') return 'amber';
    return 'cyan';
  };

  const getOverallVerdict = () => {
    if (sessions.some(s => s.verdict === 'compromised')) return 'compromised';
    if (sessions.some(s => s.verdict === 'suspicious')) return 'suspicious';
    return 'ok';
  };

  return (
    <div className="min-h-screen">
      <HyperspeedBackground verdict={getOverallVerdict()} />
      <GlassNavbar />

      <div className="relative min-h-screen pt-32 pb-16">
        <div className="max-w-7xl mx-auto px-6">
          {/* Header */}
          <div className="mb-12">
            <h1 className="text-4xl font-mono font-bold text-cyan-400 tracking-wider mb-4">
              LIVE SESSION INTEGRITY
            </h1>
            <p className="text-gray-500 font-semibold tracking-wide">
              Real-time monitoring · Fingerprint verification · Anomaly detection
            </p>
          </div>

          {/* Session Grid */}
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-cyan-400 font-mono font-bold tracking-wider animate-pulse">
                INITIALIZING...
              </div>
            </div>
          ) : sessions.length === 0 ? (
            <div className="backdrop-blur-xl bg-white/5 border border-cyan-500/20 rounded-3xl p-16 text-center">
              <div className="text-gray-600 font-mono font-bold tracking-wider">
                NO ACTIVE SESSIONS
              </div>
              <p className="text-gray-700 text-sm font-semibold mt-4">
                System ready for monitoring
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {sessions.map((session, index) => {
                const color = getVerdictColor(session.verdict);
                const isSelected = selectedSession?.id === session.id;

                return (
                  <div
                    key={session.id}
                    onClick={() => setSelectedSession(isSelected ? null : session)}
                    className={`backdrop-blur-xl bg-white/5 border border-${color}-500/20 rounded-2xl p-6 cursor-pointer transition-all duration-300 hover:border-${color}-500/40 hover:shadow-xl hover:shadow-${color}-500/10 ${
                      isSelected ? `border-${color}-500/50 shadow-2xl shadow-${color}-500/20` : ''
                    }`}
                    style={{
                      animation: `fadeInUp 0.5s ease-out ${index * 0.1}s both`,
                    }}
                  >
                    {/* Session ID */}
                    <div className="flex items-start justify-between mb-6">
                      <div>
                        <div className="text-gray-600 text-xs tracking-widest mb-2 font-mono font-bold">
                          SESSION
                        </div>
                        <div className={`text-${color}-400 font-mono font-bold tracking-wider text-lg`}>
                          {session.id}
                        </div>
                      </div>
                      <div className={`px-4 py-2 rounded-lg bg-${color}-500/10 border border-${color}-500/30`}>
                        <span className={`text-${color}-400 text-xs font-mono tracking-widest uppercase`}>
                          {session.verdict}
                        </span>
                      </div>
                    </div>

                    {/* Metrics Grid */}
                    <div className="grid grid-cols-3 gap-4 mb-4">
                      <div>
                        <div className="text-gray-600 text-xs tracking-wider mb-1 font-mono">
                          ANOMALY
                        </div>
                        <div className={`text-${color}-400 font-mono text-sm`}>
                          {(session.anomaly_score * 100).toFixed(1)}%
                        </div>
                      </div>
                      <div>
                        <div className="text-gray-600 text-xs tracking-wider mb-1 font-mono">
                          FP MATCH
                        </div>
                        <div className={`text-${color}-400 font-mono text-sm`}>
                          {session.fingerprint_mismatches === 0 ? 'OK' : `${session.fingerprint_mismatches} MISS`}
                        </div>
                      </div>
                      <div>
                        <div className="text-gray-600 text-xs tracking-wider mb-1 font-mono">
                          RTT DATA
                        </div>
                        <div className={`text-${color}-400 font-mono text-sm`}>
                          {session.timing_samples}
                        </div>
                      </div>
                    </div>

                    {/* Expanded View */}
                    {isSelected && (
                      <div className="mt-6 pt-6 border-t border-gray-800 space-y-3 animate-fadeIn">
                        <div className="text-gray-600 text-xs tracking-wider mb-2 font-mono">
                          DETAILS
                        </div>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-gray-600">Status: </span>
                            <span className={`text-${color}-400 font-mono`}>
                              {session.verdict.toUpperCase()}
                            </span>
                          </div>
                          <div>
                            <span className="text-gray-600">Last Update: </span>
                            <span className="text-gray-400 font-mono text-xs">
                              {new Date(session.last_update).toLocaleTimeString()}
                            </span>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Status bar */}
                    <div className={`mt-4 h-1 bg-gradient-to-r from-${color}-500/30 via-${color}-500/50 to-transparent rounded-full`} />
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      <style jsx>{`
        @keyframes fadeInUp {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        .animate-fadeIn {
          animation: fadeIn 0.3s ease-out;
        }
      `}</style>
      
      <Footer />
    </div>
  );
};

export default Intercept;
