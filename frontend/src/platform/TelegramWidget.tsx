import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorText, json } from './api'
import { useSite } from './SiteContext'
import type { Session } from './types'
import { Notice } from './ui'

declare global {
  interface Window {
    awardsTelegramLogin?: (identity: unknown) => void
  }
}

export function TelegramWidget({
  username,
  next,
  invite,
}: {
  username: string
  next: string
  invite: string
}) {
  const container = useRef<HTMLDivElement>(null)
  const { session } = useSite()
  const updateSession = session.update
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const element = container.current
    if (!element) return
    let active = true
    let pending = false
    window.awardsTelegramLogin = (identity) => {
      if (pending) return
      pending = true
      setBusy(true)
      setError('')
      void api<Session>(
        '/api/auth/telegram/widget',
        json('POST', { identity, invite }),
      )
        .then((result) => {
          if (!active) return
          updateSession(result)
          navigate(next, { replace: true })
        })
        .catch((failure: unknown) => {
          if (active) setError(errorText(failure))
        })
        .finally(() => {
          pending = false
          if (active) setBusy(false)
        })
    }
    const script = document.createElement('script')
    script.src = 'https://telegram.org/js/telegram-widget.js?22'
    script.async = true
    script.dataset.telegramLogin = username
    script.dataset.size = 'large'
    script.dataset.radius = '20'
    script.dataset.lang = 'ru'
    script.dataset.onauth = 'awardsTelegramLogin(user)'
    script.onerror = () => {
      if (active) setError('Не удалось загрузить Telegram. Обновите страницу.')
    }
    element.append(script)
    return () => {
      active = false
      delete window.awardsTelegramLogin
      element.replaceChildren()
    }
  }, [username, next, invite, navigate, updateSession])

  return (
    <div className="stack">
      <p>
        Сначала напиши{' '}
        <a
          href={`https://t.me/${username}?start=awards`}
          target="_blank"
          rel="noreferrer"
        >
          боту /start
        </a>
        , затем войди через Telegram.
      </p>
      <div ref={container} aria-label="Вход через Telegram" />
      {busy && <Notice>Проверяем вход…</Notice>}
      {error && <Notice error>{error}</Notice>}
    </div>
  )
}
