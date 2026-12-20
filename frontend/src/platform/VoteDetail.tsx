import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, errorText, json } from './api'
import { NomineeMedia } from './Media'
import { GuestNominees } from './GuestNominees'
import { NominationFrame } from './NominationFrame'
import { Podium } from './Podium'
import { useSite } from './SiteContext'
import type { Ballot, Nomination, Season } from './types'
import { Empty, Notice, ScheduleLine, TelegramLoginLabel } from './ui'
import { VotingCountdown } from './VotingCountdown'

const signature = (ballot: Ballot) =>
  JSON.stringify([...ballot].sort((a, b) => a.place - b.place))

export function VoteDetail({
  nomination,
  next,
  season,
  onUpdate,
}: {
  nomination: Nomination
  next?: Nomination
  season: Season
  onUpdate: () => void
}) {
  const { session } = useSite()
  const [picked, setPicked] = useState<Ballot>(nomination.ballot)
  const [saved, setSaved] = useState<Ballot>(nomination.ballot)
  const [selected, setSelected] = useState<number | null>(null)
  const [burst, setBurst] = useState(0)
  const [expelled, setExpelled] = useState<string>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const open = season.state === 'voting'
  const canVote = open && session.data?.user?.can_vote === true
  const changed = signature(picked) !== signature(saved)
  useEffect(() => {
    if (!changed) return
    function warn(event: BeforeUnloadEvent) {
      event.preventDefault()
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [changed])

  function place(nomineeId: number, rank?: number) {
    if (busy || !canVote) return
    const displaced = picked.find(
      (entry) => entry.place === rank && entry.nominee_id !== nomineeId,
    )
    setExpelled(
      nomination.nominees.find((n) => n.id === displaced?.nominee_id)?.title,
    )
    setPicked((previous) => [
      ...previous.filter(
        (entry) => entry.nominee_id !== nomineeId && entry.place !== rank,
      ),
      ...(rank ? [{ place: rank, nominee_id: nomineeId }] : []),
    ])
    setBurst((value) => value + 1)
    setError('')
  }

  async function saveVote(event: React.FormEvent) {
    event.preventDefault()
    if (busy || !changed || !canVote) return
    setBusy(true)
    setError('')
    try {
      const result = await api<{ choices: Ballot }>(
        `/api/nominations/${nomination.id}/vote`,
        json('PUT', { choices: picked }),
        (response) =>
          window.dispatchEvent(
            new CustomEvent('awards-vote-saved', {
              detail: response.headers.get('X-Awards-Bonus-Earned') === 'true',
            }),
          ),
      )
      setSaved(result.choices)
      setPicked(result.choices)
    } catch (error) {
      setError(errorText(error))
      session.refresh()
    } finally {
      setBusy(false)
      onUpdate()
    }
  }
  const entries = picked.flatMap((choice) => {
    const nominee = nomination.nominees.find((n) => n.id === choice.nominee_id)
    return nominee ? [{ ...nominee, rank: choice.place }] : []
  })
  return (
    <main className="page nomination-detail">
      <Link className="button button--light back-link" to="/nominations">
        Все номинации
      </Link>
      <header className="panel nomination-detail__heading">
        <NominationFrame icon={nomination.icon_url} frame={nomination.frame} />
        <div className="nomination-detail__copy">
          <h1>{nomination.title}</h1>
          {nomination.description && <p>{nomination.description}</p>}
        </div>
      </header>
      {!open && (
        <Notice>
          <ScheduleLine season={season} />
        </Notice>
      )}
      <VotingCountdown />
      {!session.data?.user ? (
        <GuestNominees next={`/nominations/${nomination.id}`} />
      ) : (
        <form onSubmit={saveVote}>
          <div className="actions vote-actions podium-save">
            {canVote && (
              <button
                type="submit"
                className="button"
                disabled={busy || !changed}
              >
                {busy ? 'Сохраняем…' : 'Сохранить топ-3'}
              </button>
            )}
            {open && session.data && !canVote && (
              <Link
                className="button button--light button--telegram"
                to={`/login?next=${encodeURIComponent(`/nominations/${nomination.id}`)}`}
              >
                <TelegramLoginLabel />
              </Link>
            )}
            <span className="saved-vote" role="status">
              {changed
                ? 'Есть несохранённые изменения'
                : saved.length
                  ? `Топ-3 сохранён · мест ${saved.length} из 3`
                  : 'Пьедестал пуст'}
            </span>
          </div>
          <section className="panel stack">
            <h2>Ваш пьедестал</h2>
            <p>
              Выберите претендента и поставьте на место. Первое даёт 3 очка,
              второе 2, третье 1. Можно занять часть мест, переставлять и
              снимать до закрытия.
            </p>
            <Podium
              entries={entries}
              onRemove={canVote && !busy ? (id) => place(id) : undefined}
              burst={burst}
              expelled={expelled}
            />
          </section>
          <fieldset className="vote-fieldset" disabled={busy}>
            <legend className="visually-hidden">Претенденты</legend>
            <div className="nominee-grid">
              {nomination.nominees.map((nominee) => {
                const rank = picked.find(
                  (entry) => entry.nominee_id === nominee.id,
                )?.place
                return (
                  <article
                    className={`panel nominee-card${rank ? ' nominee-card--picked' : ''}`}
                    key={nominee.id}
                  >
                    <NomineeMedia nominee={nominee} />
                    <div className="nominee-card__text">
                      <h2>{nominee.title}</h2>
                      {nominee.description && <p>{nominee.description}</p>}
                      {rank && <p className="saved-vote">Ваше {rank} место</p>}
                      {canVote && (
                        <>
                          <button
                            type="button"
                            className="button button--light"
                            aria-expanded={selected === nominee.id}
                            aria-controls={`places-${nominee.id}`}
                            onClick={() =>
                              setSelected(
                                selected === nominee.id ? null : nominee.id,
                              )
                            }
                          >
                            Выбрать место для {nominee.title}
                          </button>
                          {selected === nominee.id && (
                            <div
                              className="place-picker"
                              id={`places-${nominee.id}`}
                              role="group"
                              aria-label={`Место для ${nominee.title}`}
                            >
                              {[1, 2, 3].map((value) => (
                                <button
                                  type="button"
                                  key={value}
                                  aria-pressed={rank === value}
                                  onClick={() => place(nominee.id, value)}
                                >
                                  {value} место · {4 - value}{' '}
                                  {value === 3 ? 'очко' : 'очка'}
                                </button>
                              ))}
                              {rank && (
                                <button
                                  type="button"
                                  onClick={() => place(nominee.id)}
                                >
                                  Снять
                                </button>
                              )}
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  </article>
                )
              })}
            </div>
          </fieldset>
          {!nomination.nominees.length && (
            <section className="panel">
              <Empty>Претенденты ещё не добавлены.</Empty>
            </section>
          )}
          {error && <Notice error>{error}</Notice>}
          {!changed && (
            <Link
              className="button button--light"
              to={next ? `/nominations/${next.id}` : '/nominations'}
            >
              {next ? 'Следующая номинация' : 'К списку номинаций'}
            </Link>
          )}
        </form>
      )}
    </main>
  )
}
