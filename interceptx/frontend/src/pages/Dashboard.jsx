import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import HyperspeedBackground from '../components/HyperspeedBackground';
import GlassNavbar from '../components/GlassNavbar';
import Footer from '../components/Footer';
import { isAuthenticated } from '../services/auth';
import api from '../services/api';

const Dashboard = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState({ total: 0, ok: 0, suspicious: 0, compromised: 0 });
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated()) {
      navigate('/login');
      return;
    }

    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, [navigate]);

  const fetchData = async () => {
    try {
      const [statsRes, sessionsRes] = await Promise.all([
        api.get('/api/v1/sessions/stats').catch(() => ({ data: { total: 0, ok: 0, suspicious: 0, compromised: 0 } })),
        api.get('/api/v1/sessions').catch(() => ({ data: [] })),
      ]);
      setStats(statsRes.data || { total: 0, ok: 0, suspicious: 0, compromised: 0 });
      setSessions(Array.isArray(sessionsRes.data) ? sessionsRes.data.slice(0, 10) : []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
      setStats({ total: 0, ok: 0, suspicious: 0, compromised: 0 });
      setSessions([]);
    } finally {
      setLoading(false);
    }
  };

  const getOverallVerdict = () => {
    if (stats.compromised > 0) return 'compromised';
    if (stats.suspicious > 0) return 'suspicious';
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
              ANALYTICS & CONTROL
            </h1>
            <p className="text-gray-500 font-semibold tracking-wide">
              System-wide visibility · Integrity metrics · Session control
            </p>
          </div>

          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-cyan-400 font-mono font-bold tracking-wider animate-pulse">
                LOADING ANALYTICS...
              </div>
            </div>
          ) : (
            <>
              {/* Stats Grid */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-12">
                {[
                  { label: 'TOTAL SESSIONS', value: stats.total, color: 'gray' },
                  { label: 'OK', value: stats.ok, color: 'cyan' },
                  { label: 'SUSPICIOUS', value: stats.suspicious, color: 'amber' },
                  { label: 'COMPROMISED', value: stats.compromised, color: 'red' },
                ].map((stat, i) => (
                  <div
                    key={i}
                    className="backdrop-blur-xl bg-white/5 border border-cyan-500/20 rounded-2xl p-6 transition-all duration-500 hover:border-cyan-500/40 hover:shadow-xl hover:shadow-cyan-500/10"
                    style={{
                      animation: `slideIn 0.6s ease-out ${i * 0.1}s both`,
                    }}
                  >
                    <div className="text-gray-600 text-xs tracking-widest mb-3 font-mono font-bold">
                      {stat.label}
                    </div>
                    <div className={`text-${stat.color}-400 text-4xl font-mono font-bold tracking-wider mb-4`}>
                      {stat.value}
                    </div>
                    <div className={`h-1 bg-gradient-to-r from-${stat.color}-500/30 to-transparent rounded-full`} />
                  </div>
                ))}
              </div>

              {/* Verdict Distribution */}
              <div className="backdrop-blur-xl bg-white/5 border border-cyan-500/20 rounded-3xl p-8 mb-12">
                <h2 className="text-2xl font-mono font-bold text-cyan-400 tracking-wider mb-6">
                  VERDICT DISTRIBUTION
                </h2>
                
                <div className="space-y-4">
                  {[
                    { label: 'OK', count: stats.ok, total: stats.total, color: 'cyan' },
                    { label: 'SUSPICIOUS', count: stats.suspicious, total: stats.total, color: 'amber' },
                    { label: 'COMPROMISED', count: stats.compromised, total: stats.total, color: 'red' },
                  ].map((item, i) => {
                    const percentage = stats.total > 0 ? (item.count / stats.total) * 100 : 0;
                    
                    return (
                      <div key={i}>
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-gray-500 text-sm font-mono tracking-wider">
                            {item.label}
                          </span>
                          <span className={`text-${item.color}-400 text-sm font-mono`}>
                            {item.count} ({percentage.toFixed(1)}%)
                          </span>
                        </div>
                        <div className="h-2 bg-gray-900 rounded-full overflow-hidden">
                          <div
                            className={`h-full bg-${item.color}-500/50 rounded-full transition-all duration-1000 ease-out`}
                            style={{
                              width: `${percentage}%`,
                              transitionDelay: `${i * 0.2}s`,
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Recent Sessions Timeline */}
              <div className="backdrop-blur-xl bg-white/5 border border-cyan-500/20 rounded-3xl p-8">
                <h2 className="text-2xl font-mono font-bold text-cyan-400 tracking-wider mb-6">
                  RECENT SESSIONS
                </h2>
                
                {sessions.length === 0 ? (
                  <div className="text-center text-gray-600 font-mono font-bold py-12">
                    NO SESSION DATA
                  </div>
                ) : (
                  <div className="space-y-3">
                    {sessions.map((session, i) => {
                      const color = session.verdict === 'compromised' ? 'red' : session.verdict === 'suspicious' ? 'amber' : 'cyan';
                      
                      return (
                        <div
                          key={session.id}
                          className={`p-4 bg-black/20 border border-${color}-500/20 rounded-xl hover:border-${color}-500/40 transition-all duration-300`}
                          style={{
                            animation: `fadeInLeft 0.5s ease-out ${i * 0.05}s both`,
                          }}
                        >
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-4">
                              <div className={`w-3 h-3 rounded-full bg-${color}-500/50 shadow-lg shadow-${color}-500/50`} />
                              <span className="font-mono text-gray-400 text-sm">
                                {session.id}
                              </span>
                            </div>
                            
                            <div className="flex items-center gap-6">
                              <div className="text-right">
                                <div className="text-gray-600 text-xs font-mono">ANOMALY</div>
                                <div className={`text-${color}-400 text-sm font-mono`}>
                                  {(session.anomaly_score * 100).toFixed(1)}%
                                </div>
                              </div>
                              
                              <div className={`px-3 py-1 rounded-lg bg-${color}-500/10 border border-${color}-500/30`}>
                                <span className={`text-${color}-400 text-xs font-mono uppercase`}>
                                  {session.verdict}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="max-w-7xl mx-auto px-6 mt-16 text-center">
          <p className="text-gray-700 text-sm tracking-wide">
            InterceptX observes integrity, not content.
          </p>
        </div>
      </div>

      <style jsx>{`
        @keyframes slideIn {
          from {
            opacity: 0;
            transform: translateX(-30px);
          }
          to {
            opacity: 1;
            transform: translateX(0);
          }
        }
        @keyframes fadeInLeft {
          from {
            opacity: 0;
            transform: translateX(-20px);
          }
          to {
            opacity: 1;
            transform: translateX(0);
          }
        }
      `}</style>
      
      <Footer />
    </div>
  );
};

export default Dashboard;
