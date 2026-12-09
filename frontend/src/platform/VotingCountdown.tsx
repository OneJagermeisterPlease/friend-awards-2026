import { useEffect, useEffectEvent, useState } from 'react'
import { formatDate } from './eventTime'
import { useSite } from './SiteContext'

function countdownParts(remainingSeconds: number) {
  const days = Math.floor(remainingSeconds / 86400)
  const secondsAfterDays = remainingSeconds % 86400
  const hours = Math.floor(secondsAfterDays / 3600)
  const secondsAfterHours = secondsAfterDays % 3600
  const minutes = Math.floor(secondsAfterHours / 60)
  const seconds = secondsAfterHours % 60
  return { days, hours, minutes, seconds }
}

const pad = (value: number) => String(value).padStart(2, '0')

export function VotingCountdown() {
  const { season } = useSite()
  const { data: event, receivedAt } = season
  if (
    !event ||
    receivedAt === undefined ||
    event.state === 'closed' ||
    event.state === 'published'
  ) {
    return null
  }
  const duration = Date.parse(event.closes_at) - Date.parse(event.server_time)
  if (duration <= 0) return null
  return (
    <Countdown
      deadline={event.closes_at}
      timezone={event.timezone}
      endsAt={receivedAt + duration}
    />
  )
}

function Countdown({
  deadline,
  timezone,
  endsAt,
}: {
  deadline: string
  timezone: string
  endsAt: number
}) {
  const [timestamp, setTimestamp] = useState(() => performance.now())
  const tick = useEffectEvent(() => {
    const now = performance.now()
    setTimestamp((previous) => {
      const before = Math.max(0, Math.ceil((endsAt - previous) / 1000))
      const next = Math.max(0, Math.ceil((endsAt - now) / 1000))
      return before === next ? previous : now
    })
  })

  useEffect(() => {
    const timer = window.setInterval(() => tick(), 250)
    return () => window.clearInterval(timer)
  }, [])

  const remaining = Math.max(0, Math.ceil((endsAt - timestamp) / 1000))
  const { days, hours, minutes, seconds } = countdownParts(remaining)

  return (
    <div className="voting-countdown">
      <span>До конца голосования</span>
      <span
        className="voting-countdown__digits"
        role="timer"
        aria-label="До конца голосования"
      >
        <span>{days} д</span> <span>{pad(hours)} ч</span>{' '}
        <span>{pad(minutes)} мин</span> <span>{pad(seconds)} с</span>
      </span>
      <time dateTime={deadline}>{formatDate(deadline, timezone)}</time>
    </div>
  )
}
