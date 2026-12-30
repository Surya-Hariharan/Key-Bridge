import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { authAPI } from '../../api/accounts.js'

export default function PasswordResetPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [password, setPassword] = useState('')
  const [requested, setRequested] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const input = 'mt-2 block w-full rounded bg-gray-800 px-3 py-2 text-white'

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (requested) {
        await authAPI.confirmPasswordReset({ email, otp, password })
        navigate('/login')
      } else {
        await authAPI.requestPasswordReset(email)
        setRequested(true)
      }
    } catch (exception) {
      setError(exception.response?.data?.error || 'Could not complete the request')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-gray-950 p-6 text-white">
      <form onSubmit={submit} className="w-full max-w-sm space-y-5 rounded-xl border border-gray-700 bg-gray-900 p-6">
        <h1 className="text-2xl font-semibold">Reset password</h1>
        <label className="block">
          Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
            readOnly={requested} autoComplete="email" required className={input} />
        </label>
        {requested && (
          <>
            <p role="status">If this address is eligible, check your email for a reset code.</p>
            <label className="block">
              Reset code
              <input value={otp} onChange={(e) => setOtp(e.target.value)}
                inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required className={input} />
            </label>
            <label className="block">
              New password
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password" minLength={8} maxLength={1024} required className={input} />
            </label>
          </>
        )}
        {error && <p role="alert" className="text-red-300">{error}</p>}
        <button disabled={busy} className="w-full rounded bg-purple-700 px-4 py-2 disabled:opacity-50">
          {requested ? 'Reset password' : 'Send reset code'}
        </button>
        <Link className="block text-purple-300" to="/login">Back to sign in</Link>
      </form>
    </main>
  )
}
