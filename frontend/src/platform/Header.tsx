import { useState } from 'react'
import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import { api, errorText } from './api'
import { useSite } from './SiteContext'

export function Header() {
  const { session } = useSite()
  const user = session.data?.user
  const location = useLocation()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function logout() {
    setBusy(true)
    setError('')
    try {
      await api('/api/auth/logout', { method: 'POST' })
      session.update({ user: null })
      navigate('/')
    } catch (error) {
      setError(errorText(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <header
      className={`site-header${location.pathname === '/' ? ' site-header--cover' : ''}`}
    >
      <nav className="navigation" aria-label="Премия">
        <NavLink className="navigation__home" end to="/">
          <span className="navigation__orb" aria-hidden="true" />
          Главная
        </NavLink>
        <NavLink to="/nominations">Номинации</NavLink>
        <NavLink to="/results">Итоги</NavLink>
        {user?.admin && <NavLink to="/admin">Админка</NavLink>}
        {user ? (
          <button type="button" disabled={busy} onClick={() => void logout()}>
            Выйти
          </button>
        ) : (
          <NavLink to="/login">Войти</NavLink>
        )}
      </nav>
      {error && (
        <span className="header-error" role="alert">
          {error}
        </span>
      )}
    </header>
  )
}
