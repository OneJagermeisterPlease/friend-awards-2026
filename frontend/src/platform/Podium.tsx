import hedgehog from '../assets/hedgehog-orb.webp'
import type { CSSProperties } from 'react'
import type { Nominee } from './types'
import './podium.css'

type Entry = Nominee & { rank: number; points?: number; first_places?: number }
const places = [2, 1, 3]
const captions = ['Главный ёж района', 'Почти царь горы', 'Ёж на чиле']

export function Podium({
  entries,
  onRemove,
  burst = 0,
  expelled,
}: {
  entries: Entry[]
  onRemove?: (id: number) => void
  burst?: number
  expelled?: string
}) {
  return (
    <div className="podium-shell">
      <div className="podium" key={burst} aria-label="Пьедестал топ-3">
        {places.map((rank) => (
          <section
            className={`podium-step podium-step--${rank}`}
            key={rank}
            aria-label={`${rank} место`}
          >
            <div className="podium-guests">
              {entries
                .filter((entry) => entry.rank === rank)
                .map((entry) => (
                  <div className="podium-guest" key={`${rank}-${entry.id}`}>
                    <img
                      src={
                        entry.poster_url ??
                        (entry.kind === 'image' ? entry.media_url : hedgehog)
                      }
                      alt=""
                      width="88"
                      height="88"
                      loading="lazy"
                    />
                    <h3>{entry.title}</h3>
                    {entry.points !== undefined && (
                      <p>
                        Очки: {entry.points} · первых мест: {entry.first_places}
                      </p>
                    )}
                    {onRemove && (
                      <button
                        type="button"
                        className="podium-remove"
                        onClick={() => onRemove(entry.id)}
                        aria-label={`Снять с пьедестала ${entry.title}`}
                      >
                        Снять
                      </button>
                    )}
                  </div>
                ))}
              {!entries.some((entry) => entry.rank === rank) && (
                <span className="podium-empty" aria-hidden="true">
                  🫧
                </span>
              )}
            </div>
            <div className="podium-plinth">
              <span aria-hidden="true">
                {rank === 1 ? '🦔' : rank === 2 ? '🥈' : '🥉'}
              </span>
              <strong>{rank} место</strong>
              <small>{captions[rank - 1]}</small>
            </div>
          </section>
        ))}
        {entries.length > 0 && (
          <div className="podium-confetti" aria-hidden="true">
            {Array.from({ length: 18 }, (_, index) => (
              <i key={index} style={{ '--piece': index } as CSSProperties} />
            ))}
          </div>
        )}
        {expelled && (
          <span className="podium-expelled" aria-hidden="true">
            {expelled} 🫧 улета-а-ает!
          </span>
        )}
      </div>
    </div>
  )
}
