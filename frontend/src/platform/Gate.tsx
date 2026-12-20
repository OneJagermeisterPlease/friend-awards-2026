import { useEffect } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useSite } from './SiteContext'
import { Notice } from './ui'

export function AdminGate() {
  const { session } = useSite()
  const location = useLocation()
  const forbidden = Boolean(session.data?.user && !session.data.user.admin)
  useEffect(() => {
    if (forbidden) {
      void fetch('/api/admin/access-check', { keepalive: true }).catch(() => {})
    }
  }, [forbidden])
  if (session.error) {
    return (
      <main className="page">
        <Notice error retry={session.refresh}>
          {session.error}
        </Notice>
      </main>
    )
  }
  if (!session.data) {
    return (
      <main className="page">
        <Notice>Проверяем вход…</Notice>
      </main>
    )
  }
  if (!session.data.user?.admin) {
    return (
      <Navigate
        to={`/admin/login?next=${encodeURIComponent(location.pathname)}`}
        replace
      />
    )
  }
  return <Outlet />
}
