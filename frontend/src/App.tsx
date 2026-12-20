import { lazy, memo, Suspense, useEffect, useState } from 'react'
import { BrowserRouter, Link, Route, Routes, useMatch } from 'react-router-dom'
import Cover from './Cover'
import { WelcomeToast } from './platform/WelcomeToast'
import { BonusReward } from './platform/BonusReward'
import { AdminGate } from './platform/Gate'
import { Header } from './platform/Header'
import { LiquidGlassFilter } from './platform/LiquidGlassFilter'
import { SiteContext } from './platform/SiteContext'
import './platform/nomination-frame.css'
import './platform/nominations.css'
import './platform/admin/frame-editor.css'
import './platform/admin/nomination-admin.css'
import { MusicDock } from './platform/music/MusicDock'
import type { Season, Session } from './platform/types'
import { useResource } from './platform/useResource'
import { ViewportBubbles } from './scene/ViewportBubbles'
import './platform/platform.css'
import './platform/bubble-headings.css'

const Login = lazy(() =>
  import('./platform/Login').then((module) => ({ default: module.Login })),
)
const Voting = lazy(() =>
  import('./platform/Voting').then((module) => ({ default: module.Voting })),
)
const Admin = lazy(() =>
  import('./platform/admin/Admin').then((module) => ({
    default: module.Admin,
  })),
)
const AdminLogin = lazy(() =>
  import('./platform/admin/AdminLogin').then((module) => ({
    default: module.AdminLogin,
  })),
)
const PublicResults = lazy(() =>
  import('./platform/PublicResults').then((module) => ({
    default: module.PublicResults,
  })),
)
const SiteBubbles = memo(ViewportBubbles)
const SiteMusic = memo(MusicDock)

function Site() {
  const [partyOpen, setPartyOpen] = useState(false)
  const home = useMatch('/')
  const nominations = useMatch('/nominations/:id?')
  const showMusicAndBubbles = Boolean(home || nominations)
  const session = useResource<Session>('/api/session')
  const season = useResource<Season>('/api/season', 15000)
  const { data: event, receivedAt, refresh } = season
  const title = event?.title

  useEffect(() => {
    if (title) document.title = title
  }, [title])

  useEffect(() => {
    if (!event || receivedAt === undefined) return
    const boundaries = {
      draft: null,
      scheduled: event.opens_at,
      voting: event.closes_at,
      closed: event.results_available_at,
      published: null,
    }
    const boundary = boundaries[event.state]
    if (!boundary) return
    const remaining = Date.parse(boundary) - Date.parse(event.server_time)
    if (remaining <= 0 || remaining > 15000) return
    const delay = remaining - (performance.now() - receivedAt)
    const timer = window.setTimeout(refresh, Math.max(delay + 100, 100))
    return () => window.clearTimeout(timer)
  }, [event, receivedAt, refresh])

  return (
    <SiteContext.Provider value={{ session, season }}>
      <LiquidGlassFilter />
      <Header />
      {!partyOpen && <WelcomeToast />}
      <BonusReward
        key={session.data?.welcome?.id ?? session.data?.user?.name ?? 'guest'}
        onOpenChange={setPartyOpen}
      />
      <Suspense fallback={null}>
        <Routes>
          <Route index element={<Cover />} />
          <Route path="/login" element={<Login />} />
          <Route path="/admin/login" element={<AdminLogin />} />
          <Route path="/nominations" element={<Voting />} />
          <Route path="/nominations/:id" element={<Voting />} />
          <Route path="/results" element={<PublicResults />} />
          <Route element={<AdminGate />}>
            <Route path="/admin/*" element={<Admin />} />
          </Route>
          <Route
            path="*"
            element={
              <main className="page">
                <section className="panel stack">
                  <h1>Страница не найдена</h1>
                  <Link className="button button--light" to="/">
                    На главную
                  </Link>
                </section>
              </main>
            }
          />
        </Routes>
      </Suspense>
      {showMusicAndBubbles && <SiteBubbles />}
      {showMusicAndBubbles && <SiteMusic />}
    </SiteContext.Provider>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Site />
    </BrowserRouter>
  )
}
