import { Link, NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { useSite } from '../SiteContext'
import type { Overview } from '../types'
import { Notice } from '../ui'
import { useResource } from '../useResource'
import { AccessList } from './AccessList'
import { AdminResults } from './AdminResults'
import { AdminBonus } from './AdminBonus'
import { AdminMusic } from './AdminMusic'
import { AdminSuggestions } from './AdminSuggestions'
import { Invites } from './Invites'
import { NominationAdmin } from './NominationAdmin'
import { Schedule } from './Schedule'

export function Admin() {
  const resource = useResource<Overview>('/api/admin/overview', 3500)
  const { season } = useSite()
  const overview = resource.data
  function refresh() {
    resource.refresh()
    season.refresh()
  }
  return (
    <main className="page admin">
      <div className="page-heading page-heading--split">
        <h1>Админка премии</h1>
        <Link className="button button--light" to="/nominations">
          Предпросмотр
        </Link>
      </div>
      <nav className="admin-nav" aria-label="Админка">
        <NavLink end to="/admin">
          Расписание
        </NavLink>
        <NavLink to="/admin/nominations">Номинации</NavLink>
        <NavLink to="/admin/suggestions">Предложения</NavLink>
        <NavLink to="/admin/invitations">Приглашения</NavLink>
        <NavLink to="/admin/access">Доступ</NavLink>
        <NavLink to="/admin/bonus">Бонус</NavLink>
        <NavLink to="/admin/music">Музыка</NavLink>
        <NavLink to="/admin/results">Итоги</NavLink>
      </nav>
      {resource.error && (
        <Notice error retry={refresh}>
          {resource.error}
        </Notice>
      )}
      {overview ? (
        <Routes>
          <Route
            index
            element={<Schedule season={overview.season} refresh={refresh} />}
          />
          <Route
            path="nominations"
            element={
              <NominationAdmin
                nominations={overview.nominations}
                editable={overview.season.state === 'draft'}
                refresh={refresh}
              />
            }
          />
          <Route path="invitations" element={<Invites />} />
          <Route path="access" element={<AccessList />} />
          <Route path="bonus" element={<AdminBonus />} />
          <Route path="music" element={<AdminMusic />} />
          <Route
            path="suggestions"
            element={<AdminSuggestions timezone={overview.season.timezone} />}
          />
          <Route
            path="results"
            element={
              <AdminResults season={overview.season} refresh={refresh} />
            }
          />
          <Route path="*" element={<Navigate to="/admin" replace />} />
        </Routes>
      ) : (
        !resource.error && <Notice>Загружаем настройки…</Notice>
      )}
    </main>
  )
}
