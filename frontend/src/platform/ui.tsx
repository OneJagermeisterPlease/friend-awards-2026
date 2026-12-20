import type { ReactNode } from 'react'
import telegramMark from '../assets/telegram-mark.webp'
import type { Season } from './types'
import { formatDate, phaseLabel } from './eventTime'

export function ScheduleLine({ season }: { season: Season }) {
  if (season.state === 'draft') return <span>{phaseLabel.draft}</span>
  if (season.state === 'scheduled') {
    return <span>Старт {formatDate(season.opens_at, season.timezone)}</span>
  }
  if (season.state === 'voting') {
    return <span>До {formatDate(season.closes_at, season.timezone)}</span>
  }
  return <span>{phaseLabel[season.state]}</span>
}

export function Notice({
  children,
  retry,
  error = false,
}: {
  children: ReactNode
  retry?: () => void
  error?: boolean
}) {
  return (
    <div
      className={error ? 'notice notice--error' : 'notice'}
      role={error ? 'alert' : 'status'}
    >
      <span>{children}</span>
      {retry && (
        <button className="button button--light" onClick={retry}>
          Повторить
        </button>
      )}
    </div>
  )
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="muted">{children}</p>
}

export function TelegramLoginLabel() {
  return (
    <>
      <img
        className="button__icon"
        src={telegramMark}
        width={24}
        height={24}
        alt=""
      />
      <span>Войти через ежика в ТГ</span>
    </>
  )
}
