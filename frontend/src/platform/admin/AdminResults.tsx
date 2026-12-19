import { useState } from 'react'
import { api } from '../api'
import { ResultCards } from '../Results'
import type { Result, Season } from '../types'
import { Notice } from '../ui'
import { useResource } from '../useResource'
import { useAction } from '../useAction'

export function AdminResults({
  season,
  refresh,
}: {
  season: Season
  refresh: () => void
}) {
  if (season.state === 'draft' || season.state === 'scheduled') {
    return (
      <section className="panel">
        <h2>Итоги</h2>
        <p>Первые результаты появятся здесь с началом голосования.</p>
      </section>
    )
  }
  const final =
    season.state !== 'voting' &&
    Date.parse(season.server_time) >= Date.parse(season.results_available_at)
  return (
    <Count
      key={final ? 'final' : 'intermediate'}
      season={season}
      final={final}
      refresh={refresh}
    />
  )
}

function Count({
  season,
  final,
  refresh,
}: {
  season: Season
  final: boolean
  refresh: () => void
}) {
  const voting = season.state === 'voting'
  const confirmed = season.state === 'published'
  const resource = useResource<Result[]>(
    '/api/admin/results',
    voting ? 5000 : 0,
  )
  const action = useAction()
  const [confirming, setConfirming] = useState(false)

  function closeVoting() {
    void action.run(async () => {
      await api('/api/admin/season/close', { method: 'POST' })
      setConfirming(false)
      refresh()
    })
  }

  function confirmResults() {
    void action.run(async () => {
      await api('/api/admin/season/publish', { method: 'POST' })
      setConfirming(false)
      refresh()
    })
  }

  return (
    <div className="stack">
      <section className="panel stack">
        <h2>{final ? 'Итоги голосования' : 'Промежуточные итоги'}</h2>
        {voting && <p>Очки обновляются каждые 5 секунд.</p>}
        {voting &&
          (confirming ? (
            <div className="actions">
              <p>
                Закрыть голосование сейчас? Итоги станут видны всем, менять
                места больше нельзя.
              </p>
              <button
                className="button"
                disabled={action.busy}
                onClick={closeVoting}
              >
                Да, закрыть голосование
              </button>
              <button
                className="button button--light"
                disabled={action.busy}
                onClick={() => setConfirming(false)}
              >
                Отмена
              </button>
            </div>
          ) : (
            <button
              className="button"
              disabled={action.busy}
              onClick={() => setConfirming(true)}
            >
              Закрыть голосование
            </button>
          ))}
        {confirmed && <Notice>Итоги подтверждены</Notice>}
        {final &&
          !confirmed &&
          (confirming ? (
            <div className="actions">
              <button
                className="button"
                disabled={action.busy}
                onClick={confirmResults}
              >
                Подтвердить
              </button>
              <button
                className="button button--light"
                onClick={() => setConfirming(false)}
              >
                Отмена
              </button>
            </div>
          ) : (
            <button
              className="button"
              disabled={!resource.data || Boolean(resource.error)}
              onClick={() => setConfirming(true)}
            >
              Подтвердить итоги
            </button>
          ))}
        {action.error && <Notice error>{action.error}</Notice>}
      </section>
      {resource.error && (
        <Notice error retry={resource.refresh}>
          {resource.error}
        </Notice>
      )}
      {resource.data && !resource.error ? (
        <ResultCards results={resource.data} final={final} />
      ) : (
        !resource.error && <Notice>Считаем голоса…</Notice>
      )}
    </div>
  )
}
