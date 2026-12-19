import { useSite } from './SiteContext'
import { ResultCards } from './Results'
import type { Result } from './types'
import { Notice } from './ui'
import { useResource } from './useResource'

export function PublicResults() {
  const { season } = useSite()
  const event = season.data
  const ready =
    event &&
    (event.state === 'closed' || event.state === 'published') &&
    Date.parse(event.server_time) >= Date.parse(event.results_available_at)
  const resource = useResource<Result[]>(ready ? '/api/results' : null)
  return (
    <main className="page stack">
      <section className="panel stack">
        <h1>Итоги премии</h1>
        <p>
          Три первых места в каждой номинации. При равенстве голосов место
          общее.
        </p>
      </section>
      {season.error && (
        <Notice error retry={season.refresh}>
          {season.error}
        </Notice>
      )}
      {!ready && !season.error && (
        <Notice>Итоги откроются после окончания голосования.</Notice>
      )}
      {resource.error && (
        <Notice error retry={resource.refresh}>
          {resource.error}
        </Notice>
      )}
      {ready && !resource.data && !resource.error && (
        <Notice>Считаем голоса…</Notice>
      )}
      {resource.data && <ResultCards results={resource.data} final />}
    </main>
  )
}
