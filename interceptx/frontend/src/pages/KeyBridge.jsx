import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import HyperspeedBackground from '../components/HyperspeedBackground';
import GlassNavbar from '../components/GlassNavbar';
import Footer from '../components/Footer';
import { isAuthenticated } from '../services/auth';
import { keybridgeAPI } from '../services/api';

const KeyBridge = () => {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState([]);
  const [stats, setStats] = useState({ total: 0, ok: 0, suspicious: 0, compromised: 0 });
  const [health, setHealth] = useState(null);
  const [feederStatus, setFeederStatus] = useState(null);
  const [syncStatus, setSyncStatus] = useState(null);
  const [selectedSession, setSelectedSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) {
      navigate('/login');
      return;
    }

    fetchAll();
    const interval = setInterval(fetchAll, 5000);
    return () => clearInterval(interval);
  }, [navigate]);

  const fetchAll = async () => {
    try {
      const [sessionsRes, statsRes, healthRes, feederRes, syncRes] = await Promise.all([
        keybridgeAPI.getSessions().catch(() => ({ data: [] })),
        keybridgeAPI.getStats().catch(() => ({ data: { total: 0, ok: 0, suspicious: 0, compromised: 0 } })),
        keybridgeAPI.health().catch(() => ({ data: { status: 'unreachable' } })),
        keybridgeAPI.getFeederStatus().catch(() => ({ data: { running: false } })),
        keybridgeAPI.getSyncStatus().catch(() => ({ data: { running: false } })),
      ]);

      setSessions(Array.isArray(sessionsRes.data) ? sessionsRes.data : []);
      setStats(statsRes.data || { total: 0, ok: 0, suspicious: 0, compromised: 0 });
      setHealth(healthRes.data);
      setFeederStatus(feederRes.data);
      setSyncStatus(syncRes.data);
    } catch (error) {
      console.error('Failed to fetch KeyBridge data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async () => {
    setSyncing(true);
    try {
      await keybridgeAPI.triggerSync();
      await fetchAll();
    } catch (error) {
      console.error('Sync failed:', error);
    } finally {
      setSyncing(false);
    }
  };

  const handleSuspend = async (sessionId) => {
    try {
      await keybridgeAPI.suspendSession(sessionId);
      await fetchAll();
    } catch (error) {
      console.error('Suspend failed:', error);
    }
  };

  const getVerdictColor = (verdict) => {
    if (verdict === 'compromised') return 'red';
    if (verdict === 'suspicious') return 'amber';
    return 'cyan';
  };

  const getOverallVerdict = () => {
    if (stats.compromised > 0) return 'compromised';
    if (stats.suspicious > 0) return 'suspicious';
    return 'ok';
  };

  const getHealthColor = () => {
    if (!health) return 'gray';
    if (health.status === 'healthy') return 'cyan';
    if (health.status === 'unreachable') return 'red';
    return 'amber';
  };

  const getHealthLabel = () => {
    if (!health) return 'UNKNOWN';
    return health.status?.toUpperCase() || 'UNKNOWN';
  };

  return (
    <div className="min-h-screen">
      <HyperspeedBackground verdict={getOverallVerdict()} />
      <GlassNavbar />

      <div className="relative min-h-screen pt-32 pb-16">
        <div className="max-w-7xl mx-auto px-6">
          {/* Header */}
          <div className="mb-12 flex items-end justify-between">
            <div>
              <h1 className="text-4xl font-mono font-bold text-cyan-400 tracking-wider mb-4">
                KEYBRIDGE LINK
              </h1>
              <p className="text-gray-500 font-semibold tracking-wide">
                Real-time bridge · Session sync · Cross-platform monitoring
              </p>
            </div>

            {/* KeyBridge Health Badge */}
            <div className="flex items-center gap-4">
              <div className={`px-4 py-2 rounded-lg bg-${getHealthColor()}-500/10 border border-${getHealthColor()}-500/30`}>
                <div className="flex items-center gap-2">
                  <div className={`w-2 h-2 rounded-full bg-${getHealthColor()}-400 ${
                    health?.status === 'healthy' ? 'animate-pulse' : ''
                  }`} />
                  <span className={`text-${getHealthColor()}-400 text-xs font-mono tracking-widest`}>
                    KEYBRIDGE: {getHealthLabel()}
                  </span>
                </div>
              </div>

              <button
                onClick={handleSync}
                disabled={syncing}
                className="px-4 py-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30 
                           text-cyan-400 text-xs font-mono tracking-widest
                           hover:bg-cyan-500/20 hover:border-cyan-500/50 
                           transition-all duration-300 disabled:opacity-50"
              >
                {syncing ? 'SYNCING...' : 'SYNC NOW'}
              </button>
            </div>
          </div>

          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-cyan-400 font-mono font-bold tracking-wider animate-pulse">
                LINKING TO KEYBRIDGE...
              </div>
            </div>
          ) : (
            <>
              {/* Stats Grid */}
              <div className="grid grid-cols-1 md:grid-cols-5 gap-6 mb-12">
                {[
                  { label: 'TOTAL', value: stats.total, color: 'gray' },
                  { label: 'OK', value: stats.ok, color: 'cyan' },
                  { label: 'SUSPICIOUS', value: stats.suspicious, color: 'amber' },
                  { label: 'COMPROMISED', value: stats.compromised, color: 'red' },
                  { label: 'RTT FEEDER', value: feederStatus?.running ? 'ACTIVE' : 'OFF', color: feederStatus?.running ? 'cyan' : 'gray' },
                ].map((stat, i) => (
                  <div
                    key={i}
                    className="backdrop-blur-xl bg-white/5 border border-cyan-500/20 rounded-2xl p-6 transition-all duration-500 hover:border-cyan-500/40 hover:shadow-xl hover:shadow-cyan-500/10"
                    style={{ animation: `slideIn 0.6s ease-out ${i * 0.1}s both` }}
                  >
                    <div className="text-gray-600 text-xs tracking-widest mb-3 font-mono font-bold">
                      {stat.label}
                    </div>
                    <div className={`text-${stat.color}-400 text-3xl font-mono font-bold tracking-wider mb-4`}>
                      {stat.value}
                    </div>
                    <div className={`h-1 bg-gradient-to-r from-${stat.color}-500/30 to-transparent rounded-full`} />
                  </div>
                ))}
              </div>

              {/* Sync Status Panel */}
              {syncStatus && (
                <div className="backdrop-blur-xl bg-white/5 border border-cyan-500/20 rounded-2xl p-6 mb-8">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-gray-600 text-xs tracking-widest mb-2 font-mono font-bold">
                        SYNC WORKER
                      </div>
                      <div className="flex items-center gap-4 text-sm font-mono">
                        <span className={`text-${syncStatus.running ? 'cyan' : 'gray'}-400`}>
                          {syncStatus.running ? '● ACTIVE' : '○ INACTIVE'}
                        </span>
                        <span className="text-gray-600">|</span>
                        <span className="text-gray-400">
                          {syncStatus.total_syncs || 0} syncs
                        </span>
                        <span className="text-gray-600">|</span>
                        <span className="text-gray-400">
                          interval: {syncStatus.sync_interval_seconds || 0}s
                        </span>
                        {syncStatus.last_sync && (
                          <>
                            <span className="text-gray-600">|</span>
                            <span className="text-gray-400">
                              last: {new Date(syncStatus.last_sync).toLocaleTimeString()}
                            </span>
                          </>
                        )}
                      </div>
                    </div>
                    <div className="text-gray-600 text-xs font-mono">
                      {syncStatus.keybridge_url || 'N/A'}
                    </div>
                  </div>
                </div>
              )}

              {/* Session Grid */}
              {sessions.length === 0 ? (
                <div className="backdrop-blur-xl bg-white/5 border border-cyan-500/20 rounded-3xl p-16 text-center">
                  <div className="text-gray-600 font-mono font-bold tracking-wider text-lg mb-4">
                    NO KEYBRIDGE SESSIONS
                  </div>
                  <p className="text-gray-700 text-sm font-semibold">
                    {health?.status === 'healthy'
                      ? 'KeyBridge is connected. Create sessions in KeyBridge to see them here.'
                      : 'KeyBridge is not reachable. Start KeyBridge on port 5000 to enable session monitoring.'}
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="text-gray-600 text-xs tracking-widest font-mono font-bold mb-4">
                    MONITORED SESSIONS ({sessions.length})
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {sessions.map((session, index) => {
                      const sessionId = session.id || session.session_id;
                      const color = getVerdictColor(session.verdict);
                      const isSelected = selectedSession === sessionId;

                      return (
                        <div
                          key={sessionId}
                          onClick={() => setSelectedSession(isSelected ? null : sessionId)}
                          className={`backdrop-blur-xl bg-white/5 border border-${color}-500/20 rounded-2xl p-6 
                                     cursor-pointer transition-all duration-300 
                                     hover:border-${color}-500/40 hover:shadow-xl hover:shadow-${color}-500/10 
                                     ${isSelected ? `border-${color}-500/50 shadow-2xl shadow-${color}-500/20` : ''}`}
                          style={{ animation: `fadeInUp 0.5s ease-out ${index * 0.1}s both` }}
                        >
                          {/* Session Header */}
                          <div className="flex items-start justify-between mb-6">
                            <div>
                              <div className="text-gray-600 text-xs tracking-widest mb-2 font-mono font-bold">
                                SESSION
                              </div>
                              <div className={`text-${color}-400 font-mono font-bold tracking-wider`}>
                                {sessionId}
                              </div>
                            </div>
                            <div className={`px-4 py-2 rounded-lg bg-${color}-500/10 border border-${color}-500/30`}>
                              <span className={`text-${color}-400 text-xs font-mono tracking-widest uppercase`}>
                                {session.verdict || 'UNKNOWN'}
                              </span>
                            </div>
                          </div>

                          {/* Metrics */}
                          <div className="grid grid-cols-3 gap-4 mb-4">
                            <div>
                              <div className="text-gray-600 text-xs tracking-wider mb-1 font-mono">ANOMALY</div>
                              <div className={`text-${color}-400 font-mono text-sm`}>
                                {((session.anomaly_score || 0) * 100).toFixed(1)}%
                              </div>
                            </div>
                            <div>
                              <div className="text-gray-600 text-xs tracking-wider mb-1 font-mono">FP MATCH</div>
                              <div className={`text-${color}-400 font-mono text-sm`}>
                                {(session.fingerprint_mismatches || 0) === 0 ? 'OK' : `${session.fingerprint_mismatches} MISS`}
                              </div>
                            </div>
                            <div>
                              <div className="text-gray-600 text-xs tracking-wider mb-1 font-mono">RTT DATA</div>
                              <div className={`text-${color}-400 font-mono text-sm`}>
                                {session.timing_samples || 0}
                              </div>
                            </div>
                          </div>

                          {/* Expanded View */}
                          {isSelected && (
                            <div className="mt-6 pt-6 border-t border-gray-800 space-y-4 animate-fadeIn">
                              <div className="text-gray-600 text-xs tracking-wider mb-2 font-mono font-bold">
                                DETAILS
                              </div>

                              <div className="grid grid-cols-2 gap-4 text-sm">
                                <div>
                                  <span className="text-gray-600">Verdict: </span>
                                  <span className={`text-${color}-400 font-mono`}>
                                    {(session.verdict || 'unknown').toUpperCase()}
                                  </span>
                                </div>
                                <div>
                                  <span className="text-gray-600">Score: </span>
                                  <span className={`text-${color}-400 font-mono`}>
                                    {((session.anomaly_score || 0) * 100).toFixed(1)}%
                                  </span>
                                </div>
                              </div>

                              {/* Anomaly Score Bar */}
                              <div>
                                <div className="text-gray-600 text-xs tracking-wider mb-2 font-mono">ANOMALY LEVEL</div>
                                <div className="h-2 bg-gray-900 rounded-full overflow-hidden">
                                  <div
                                    className={`h-full rounded-full transition-all duration-1000 ${
                                      (session.anomaly_score || 0) > 0.7
                                        ? 'bg-red-500/70'
                                        : (session.anomaly_score || 0) > 0.4
                                        ? 'bg-amber-500/70'
                                        : 'bg-cyan-500/70'
                                    }`}
                                    style={{ width: `${(session.anomaly_score || 0) * 100}%` }}
                                  />
                                </div>
                              </div>

                              {/* Suspend Button for compromised sessions */}
                              {session.verdict === 'compromised' && (
                                <button
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    handleSuspend(sessionId);
                                  }}
                                  className="w-full mt-4 px-4 py-3 rounded-xl bg-red-500/10 border border-red-500/30 
                                             text-red-400 text-xs font-mono tracking-widest
                                             hover:bg-red-500/20 hover:border-red-500/50 
                                             transition-all duration-300"
                                >
                                  SUSPEND IN KEYBRIDGE
                                </button>
                              )}
                            </div>
                          )}

                          {/* Status Bar */}
                          <div className={`mt-4 h-1 bg-gradient-to-r from-${color}-500/30 via-${color}-500/50 to-transparent rounded-full`} />
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      <style jsx>{`
        @keyframes slideIn {
          from { opacity: 0; transform: translateY(30px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes fadeInUp {
          from { opacity: 0; transform: translateY(20px); }
          to { opacity: 1; transform: translateY(0); }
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

export default KeyBridge;
