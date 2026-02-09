import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { interceptxAPI } from '../services/api'

const InterceptXPage = () => {
  const navigate = useNavigate()
  const [sessions, setSessions] = useState([])
  const [stats, setStats] = useState({ total: 0, ok: 0, suspicious: 0, compromised: 0 })
  const [selectedSession, setSelectedSession] = useState(null)
  const [sessionDetail, setSessionDetail] = useState(null)
  const [serviceHealth, setServiceHealth] = useState(null)
  const [feederStatus, setFeederStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Fetch all data
  const fetchData = useCallback(async () => {
    try {
      const [sessionsRes, statsRes, healthRes, feederRes] = await Promise.allSettled([
        interceptxAPI.getSessions(),
        interceptxAPI.getStats(),
        interceptxAPI.health(),
        interceptxAPI.getFeederStatus(),
      ])

      if (sessionsRes.status === 'fulfilled') {
        setSessions(Array.isArray(sessionsRes.value.data) ? sessionsRes.value.data : [])
      }
      if (statsRes.status === 'fulfilled') {
        setStats(statsRes.value.data)
      }
      if (healthRes.status === 'fulfilled') {
        setServiceHealth(healthRes.value.data)
      }
      if (feederRes.status === 'fulfilled') {
        setFeederStatus(feederRes.value.data)
      }

      setError(null)
    } catch (err) {
      console.error('InterceptX fetch error:', err)
      setError('Failed to connect to InterceptX service')
    } finally {
      setLoading(false)
    }
  }, [])

  // Auto-refresh every 5 seconds
  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 5000)
    return () => clearInterval(interval)
  }, [fetchData])

  // Fetch session details when selected
  useEffect(() => {
    if (!selectedSession) {
      setSessionDetail(null)
      return
    }

    const fetchDetail = async () => {
      try {
        const res = await interceptxAPI.getSession(selectedSession)
        setSessionDetail(res.data)
      } catch (err) {
        console.error('Failed to fetch session detail:', err)
        setSessionDetail(null)
      }
    }

    fetchDetail()
    const interval = setInterval(fetchDetail, 3000)
    return () => clearInterval(interval)
  }, [selectedSession])

  const getVerdictColor = (verdict) => {
    switch (verdict?.toLowerCase()) {
      case 'compromised': return { bg: 'bg-red-500/10', border: 'border-red-500/30', text: 'text-red-400', glow: 'shadow-red-500/20' }
      case 'suspicious': return { bg: 'bg-amber-500/10', border: 'border-amber-500/30', text: 'text-amber-400', glow: 'shadow-amber-500/20' }
      default: return { bg: 'bg-emerald-500/10', border: 'border-emerald-500/30', text: 'text-emerald-400', glow: 'shadow-emerald-500/20' }
    }
  }

  const getOverallStatus = () => {
    if (stats.compromised > 0) return 'COMPROMISED'
    if (stats.suspicious > 0) return 'SUSPICIOUS'
    return 'SECURE'
  }

  const overallStatusColors = {
    COMPROMISED: 'from-red-600 to-red-900',
    SUSPICIOUS: 'from-amber-600 to-amber-900',
    SECURE: 'from-emerald-600 to-emerald-900',
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-2 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-cyan-400 font-mono tracking-widest animate-pulse">INITIALIZING INTERCEPTX...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <div className="border-b border-gray-800 bg-gray-950/80 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <button
                onClick={() => navigate('/dashboard')}
                className="text-gray-400 hover:text-white transition-colors"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                </svg>
              </button>
              <div>
                <h1 className="text-2xl font-mono font-bold tracking-wider">
                  <span className="text-cyan-400">INTERCEPT</span>
                  <span className="text-white">X</span>
                </h1>
                <p className="text-gray-500 text-xs font-mono tracking-wider">
                  PASSIVE SESSION MONITORING
                </p>
              </div>
            </div>

            <div className="flex items-center gap-4">
              {/* Service Status Indicator */}
              <div className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${
                  serviceHealth?.status === 'healthy' ? 'bg-emerald-400 animate-pulse' :
                  serviceHealth?.status === 'disabled' ? 'bg-gray-500' :
                  'bg-red-400'
                }`} />
                <span className="text-xs font-mono text-gray-400">
                  {serviceHealth?.status === 'healthy' ? 'ONLINE' :
                   serviceHealth?.status === 'disabled' ? 'DISABLED' : 'OFFLINE'}
                </span>
              </div>

              {/* RTT Feeder Status */}
              {feederStatus && (
                <div className="flex items-center gap-2 px-3 py-1 bg-gray-800/50 rounded-lg border border-gray-700/50">
                  <div className={`w-2 h-2 rounded-full ${feederStatus.running ? 'bg-cyan-400 animate-pulse' : 'bg-gray-500'}`} />
                  <span className="text-xs font-mono text-gray-400">
                    RTT FEED: {feederStatus.active_sessions} active
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8">
        {/* Overall Status Banner */}
        <div className={`mb-8 p-6 rounded-2xl bg-gradient-to-r ${overallStatusColors[getOverallStatus()]} bg-opacity-20 border border-white/10`}>
          <div className="flex items-center justify-between">
            <div>
              <div className="text-xs font-mono tracking-widest text-white/60 mb-1">SYSTEM VERDICT</div>
              <div className="text-3xl font-mono font-bold tracking-wider">{getOverallStatus()}</div>
            </div>
            <div className="grid grid-cols-4 gap-6 text-center">
              <div>
                <div className="text-2xl font-mono font-bold text-white">{stats.total}</div>
                <div className="text-xs font-mono text-white/60">TOTAL</div>
              </div>
              <div>
                <div className="text-2xl font-mono font-bold text-emerald-300">{stats.ok}</div>
                <div className="text-xs font-mono text-emerald-300/60">OK</div>
              </div>
              <div>
                <div className="text-2xl font-mono font-bold text-amber-300">{stats.suspicious}</div>
                <div className="text-xs font-mono text-amber-300/60">SUSPECT</div>
              </div>
              <div>
                <div className="text-2xl font-mono font-bold text-red-300">{stats.compromised}</div>
                <div className="text-xs font-mono text-red-300/60">COMPROM</div>
              </div>
            </div>
          </div>
        </div>

        {error && (
          <div className="mb-6 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 font-mono text-sm">
            {error}
          </div>
        )}

        {/* Session Grid */}
        {sessions.length === 0 ? (
          <div className="text-center py-20 bg-gray-900/50 rounded-2xl border border-gray-800">
            <div className="text-6xl mb-4">🛡️</div>
            <h3 className="text-xl font-mono font-bold text-gray-400 tracking-wider mb-2">
              NO ACTIVE SESSIONS
            </h3>
            <p className="text-gray-600 text-sm font-mono">
              Sessions will appear here automatically when created in Keybridge
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {sessions.map((session) => {
              const colors = getVerdictColor(session.verdict)
              const isSelected = selectedSession === session.id

              return (
                <div
                  key={session.id}
                  onClick={() => setSelectedSession(isSelected ? null : session.id)}
                  className={`
                    relative overflow-hidden rounded-2xl border cursor-pointer
                    transition-all duration-300 backdrop-blur-xl
                    ${colors.border} ${colors.bg}
                    hover:shadow-xl ${isSelected ? `shadow-2xl ${colors.glow} ring-1 ring-white/10` : ''}
                  `}
                >
                  {/* Session Header */}
                  <div className="p-6">
                    <div className="flex items-start justify-between mb-6">
                      <div>
                        <div className="text-gray-500 text-xs tracking-widest mb-1 font-mono font-bold">
                          SESSION
                        </div>
                        <div className={`${colors.text} font-mono font-bold tracking-wider text-sm`}>
                          {session.id}
                        </div>
                      </div>
                      <div className={`px-4 py-2 rounded-lg ${colors.bg} border ${colors.border}`}>
                        <span className={`${colors.text} text-xs font-mono tracking-widest uppercase font-bold`}>
                          {session.verdict}
                        </span>
                      </div>
                    </div>

                    {/* Metrics */}
                    <div className="grid grid-cols-3 gap-4">
                      <div>
                        <div className="text-gray-500 text-xs tracking-wider mb-1 font-mono">ANOMALY</div>
                        <div className={`${colors.text} font-mono font-bold`}>
                          {(session.anomaly_score * 100).toFixed(1)}%
                        </div>
                      </div>
                      <div>
                        <div className="text-gray-500 text-xs tracking-wider mb-1 font-mono">FP MATCH</div>
                        <div className={`${colors.text} font-mono font-bold`}>
                          {session.fingerprint_mismatches === 0 ? 'OK' : `${session.fingerprint_mismatches} MISS`}
                        </div>
                      </div>
                      <div>
                        <div className="text-gray-500 text-xs tracking-wider mb-1 font-mono">RTT DATA</div>
                        <div className={`${colors.text} font-mono font-bold`}>
                          {session.timing_samples}
                        </div>
                      </div>
                    </div>

                    {/* Expanded Detail */}
                    {isSelected && sessionDetail && (
                      <div className="mt-6 pt-6 border-t border-gray-700/50 space-y-4 animate-in fade-in duration-300">
                        <div className="text-gray-500 text-xs tracking-widest font-mono font-bold mb-3">
                          DETAILED ANALYSIS
                        </div>

                        {/* Explanation */}
                        <div className="p-3 bg-gray-800/50 rounded-lg">
                          <div className="text-gray-400 text-xs font-mono mb-1">EXPLANATION</div>
                          <div className={`${colors.text} font-mono text-sm`}>
                            {sessionDetail.explanation || 'No anomalies detected'}
                          </div>
                        </div>

                        {/* Timing Statistics */}
                        {sessionDetail.timing_statistics && (
                          <div className="grid grid-cols-2 gap-3">
                            <div className="p-3 bg-gray-800/50 rounded-lg">
                              <div className="text-gray-400 text-xs font-mono mb-1">AVG RTT</div>
                              <div className="text-cyan-400 font-mono text-sm">
                                {sessionDetail.timing_statistics.mean_rtt
                                  ? `${sessionDetail.timing_statistics.mean_rtt.toFixed(2)} ms`
                                  : 'N/A'}
                              </div>
                            </div>
                            <div className="p-3 bg-gray-800/50 rounded-lg">
                              <div className="text-gray-400 text-xs font-mono mb-1">STD DEV</div>
                              <div className="text-cyan-400 font-mono text-sm">
                                {sessionDetail.timing_statistics.std_dev
                                  ? `${sessionDetail.timing_statistics.std_dev.toFixed(2)} ms`
                                  : 'N/A'}
                              </div>
                            </div>
                            <div className="p-3 bg-gray-800/50 rounded-lg">
                              <div className="text-gray-400 text-xs font-mono mb-1">SAMPLES</div>
                              <div className="text-cyan-400 font-mono text-sm">
                                {sessionDetail.timing_statistics.sample_count}
                              </div>
                            </div>
                            <div className="p-3 bg-gray-800/50 rounded-lg">
                              <div className="text-gray-400 text-xs font-mono mb-1">VARIANCE</div>
                              <div className="text-cyan-400 font-mono text-sm">
                                {sessionDetail.timing_statistics.variance
                                  ? `${sessionDetail.timing_statistics.variance.toFixed(2)}`
                                  : 'N/A'}
                              </div>
                            </div>
                          </div>
                        )}

                        {/* Anomaly Score Bar */}
                        <div>
                          <div className="flex justify-between text-xs font-mono text-gray-400 mb-2">
                            <span>ANOMALY SCORE</span>
                            <span>{(session.anomaly_score * 100).toFixed(1)}%</span>
                          </div>
                          <div className="w-full bg-gray-800 rounded-full h-2">
                            <div
                              className={`h-2 rounded-full transition-all duration-500 ${
                                session.anomaly_score > 0.7 ? 'bg-red-500' :
                                session.anomaly_score > 0.4 ? 'bg-amber-500' :
                                'bg-emerald-500'
                              }`}
                              style={{ width: `${Math.min(session.anomaly_score * 100, 100)}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Bottom accent bar */}
                  <div className={`h-1 bg-gradient-to-r ${
                    session.verdict === 'compromised' ? 'from-red-500/50 via-red-500/80 to-transparent' :
                    session.verdict === 'suspicious' ? 'from-amber-500/50 via-amber-500/80 to-transparent' :
                    'from-emerald-500/50 via-emerald-500/80 to-transparent'
                  }`} />
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}

export default InterceptXPage
