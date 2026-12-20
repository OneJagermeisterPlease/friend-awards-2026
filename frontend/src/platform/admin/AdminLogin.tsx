import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { api, errorText, json } from '../api'
import { useSite } from '../SiteContext'
import type { Session } from '../types'
import { Notice } from '../ui'

export function AdminLogin() {
  const { session } = useSite()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const requested = params.get('next') ?? '/admin'
  const next =
    /^\/admin(?:\/(?:nominations|suggestions|invitations|results))?$/.test(
      requested,
    )
      ? requested
      : '/admin'
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const form = event.currentTarget
    const token = new FormData(form).get('token')
    setBusy(true)
    setError('')
    try {
      const signedIn = await api<Session>(
        '/api/auth/admin',
        json('POST', { token }),
      )
      form.reset()
      session.update(signedIn)
      navigate(next, { replace: true })
    } catch (failure) {
      setError(errorText(failure))
    } finally {
      setBusy(false)
    }
  }

  if (session.data?.user?.admin) return <Navigate to={next} replace />

  return (
    <main className="page page--narrow">
      <section className="panel login">
        <h1>Вход в админку</h1>
        <form className="form" onSubmit={(event) => void signIn(event)}>
          <label>
            Токен организатора
            <input
              type="password"
              name="token"
              autoComplete="current-password"
              spellCheck={false}
              required
              disabled={busy}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? 'admin-login-error' : undefined}
            />
          </label>
          {error && (
            <div id="admin-login-error">
              <Notice error>{error}</Notice>
            </div>
          )}
          <button type="submit" className="button" disabled={busy}>
            {busy ? 'Проверяем токен…' : 'Войти в админку'}
          </button>
        </form>
        <Link className="button button--light" to="/login">
          Войти через Telegram
        </Link>
        <Link className="button button--light" to="/nominations">
          К номинациям
        </Link>
      </section>
    </main>
  )
}
