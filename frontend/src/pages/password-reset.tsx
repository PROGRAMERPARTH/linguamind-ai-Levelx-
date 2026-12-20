import { FormEvent, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { Button, Card, ErrorMessage } from '../components/ui'
import { APIError, api } from '../services/api'

export function PasswordResetPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const token = searchParams.get('token')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [working, setWorking] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    setWorking(true)
    setError('')
    setMessage('')
    try {
      if (token) {
        await api('/auth/reset-password', {
          method: 'POST',
          auth: false,
          body: JSON.stringify({ token, new_password: values.get('password') }),
        })
        setMessage('Your password has been updated. Sign in with the new password.')
        window.setTimeout(() => navigate('/login'), 1500)
      } else {
        const result = await api<{ message: string }>('/auth/forgot-password', {
          method: 'POST',
          auth: false,
          body: JSON.stringify({ email: values.get('email') }),
        })
        setMessage(result.message)
      }
    } catch (requestError) {
      setError(requestError instanceof APIError ? requestError.message : 'The service is unavailable. Please try again.')
    } finally {
      setWorking(false)
    }
  }

  return <main className="auth-page">
    <Link className="brand auth-brand" to="/"><span className="brand-mark">L</span>linguamind</Link>
    <Card className="auth-card">
      <span className="eyebrow">ACCOUNT RECOVERY</span>
      <h1>{token ? 'Choose a new password.' : 'Reset your password.'}</h1>
      <p>{token ? 'Reset links expire after 30 minutes and can only be used once.' : 'We’ll send a one-time reset link if the account exists.'}</p>
      {error && <ErrorMessage message={error} />}
      {message && <p role="status">{message}</p>}
      {!message ? <form onSubmit={submit}>
        {token
          ? <label>New password<input type="password" name="password" required minLength={8} maxLength={128} autoComplete="new-password" /></label>
          : <label>Email<input type="email" name="email" required autoComplete="email" placeholder="you@example.com" /></label>}
        <Button className="wide" disabled={working}>{working ? 'Please wait…' : token ? 'Update password' : 'Send reset link'} <ArrowRight size={17} /></Button>
      </form> : null}
      <p className="auth-switch"><Link to="/login">Return to sign in</Link></p>
    </Card>
  </main>
}
