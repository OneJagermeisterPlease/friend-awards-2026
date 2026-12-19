import { Link, useParams } from 'react-router-dom'
import { NominationFrame } from './NominationFrame'
import { NominationHero } from './NominationHero'
import { SuggestionForm } from './SuggestionForm'
import { VoteDetail } from './VoteDetail'
import { VotingCountdown } from './VotingCountdown'
import { useSite } from './SiteContext'
import type { Nomination } from './types'
import { Empty, Notice, ScheduleLine } from './ui'
import { useResource } from './useResource'
import './nominations.css'

export function Voting() {
  const { id } = useParams()
  const { season, session } = useSite()
  const event = season.data
  const user = session.data?.user
  const hiddenDraft = event?.state === 'draft' && !user?.admin
  const catalog = useResource<Nomination[]>(
    event && !hiddenDraft ? '/api/nominations' : null,
  )

  if (hiddenDraft) {
    return (
      <main className="page nomination-page nomination-page--draft">
        <NominationHero>
          <p>Организатор ещё готовит номинации.</p>
        </NominationHero>
        {!id && user && <SuggestionForm />}
      </main>
    )
  }
  if (!event || !catalog.data) {
    const error = catalog.error || season.error
    return (
      <main className="page nomination-page">
        <Notice
          error={Boolean(error)}
          retry={
            error
              ? () => {
                  catalog.refresh()
                  season.refresh()
                }
              : undefined
          }
        >
          {error || 'Загружаем номинации…'}
        </Notice>
        {!id && user && <SuggestionForm />}
      </main>
    )
  }
  if (id) {
    const position = catalog.data.findIndex(
      (nomination) => String(nomination.id) === id,
    )
    const nomination = catalog.data[position]
    return nomination ? (
      <VoteDetail
        key={nomination.id}
        nomination={nomination}
        next={catalog.data[position + 1]}
        season={event}
        onUpdate={() => {
          catalog.refresh()
          season.refresh()
        }}
      />
    ) : (
      <main className="page">
        <section className="panel stack">
          <h1 className="nomination-page__missing">Номинация недоступна</h1>
          <Link className="button button--light" to="/nominations">
            Все номинации
          </Link>
        </section>
      </main>
    )
  }
  const voted = catalog.data.filter(
    (nomination) => nomination.ballot.length > 0,
  ).length
  return (
    <main className="page nomination-page">
      <NominationHero onAir={event.state === 'voting'}>
        {event.state !== 'draft' && event.state !== 'voting' && (
          <p>
            <ScheduleLine season={event} />
          </p>
        )}
        <VotingCountdown />
      </NominationHero>
      {user && <SuggestionForm />}
      {catalog.error && (
        <Notice error retry={catalog.refresh}>
          {catalog.error}
        </Notice>
      )}
      {event.state === 'draft' && <Notice>Предпросмотр организатора</Notice>}
      {catalog.data.length ? (
        <>
          {user?.can_vote && (
            <div className="panel progress">
              <label htmlFor="voting-progress">
                Вы проголосовали в {voted} из {catalog.data.length} номинаций
              </label>
              <progress
                id="voting-progress"
                value={voted}
                max={catalog.data.length}
              />
            </div>
          )}
          <div className="nomination-grid">
            {catalog.data.map((nomination) => (
              <Link
                className="nomination-card"
                to={`/nominations/${nomination.id}`}
                key={nomination.id}
              >
                <NominationFrame
                  icon={nomination.icon_url}
                  frame={nomination.frame}
                />
                <div className="nomination-card__copy">
                  <h2>{nomination.title}</h2>
                  {nomination.ballot.length > 0 && (
                    <span className="saved-vote">Топ-3 сохранён</span>
                  )}
                </div>
              </Link>
            ))}
          </div>
        </>
      ) : (
        <section className="panel">
          <Empty>Номинации ещё не добавлены.</Empty>
        </section>
      )}
    </main>
  )
}
