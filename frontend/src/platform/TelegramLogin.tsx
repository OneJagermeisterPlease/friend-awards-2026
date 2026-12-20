import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorText, json, messageFor } from './api'
import { useSite } from './SiteContext'
import type { Session } from './types'
import { Notice, TelegramLoginLabel } from './ui'

type LoginCode = { url: string; expires_at: string }
type Status = { state: string }
const endpoint = '/api/auth/telegram/code'

export function TelegramLogin({
  next,
  invite,
}: {
  next: string
  invite: string
}) {
  const { session } = useSite()
  const updateSession = session.update
  const navigate = useNavigate()
  const [link, setLink] = useState('')
  const [waiting, setWaiting] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const generation = useRef(0)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    let timer: ReturnType<typeof setTimeout>
    const current = generation.current
    async function poll() {
      try {
        const { state } = await api<Status>(endpoint)
        if (!active || current !== generation.current) return
        if (state === 'confirmed') {
          const result = await api<Session>(
            '/api/auth/telegram/complete',
            json('POST', {}),
          ).catch((failure: unknown) => {
            if (active) {
              setWaiting(false)
              setLink('')
              setError(errorText(failure))
            }
            return null
          })
          if (!result) return
          if (!active || current !== generation.current) return
          updateSession(result)
          navigate(next, { replace: true })
          return
        }
        if (state === 'pending' || state === 'awaiting') {
          setWaiting(true)
          setError('')
          timer = setTimeout(() => void poll(), 1500)
          return
        }
        setWaiting(false)
        setLink('')
        if (state !== 'idle')
          setError(
            messageFor(
              state === 'denied'
                ? 'access_denied'
                : state === 'cancelled'
                  ? 'login_cancelled'
                  : 'login_expired',
            ),
          )
      } catch (failure) {
        if (!active || current !== generation.current) return
        setError(errorText(failure))
        timer = setTimeout(() => void poll(), 1500)
      }
    }
    void poll()
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [revision, next, navigate, updateSession])

  async function begin() {
    if (busy) return
    const popup = window.open('about:blank', '_blank')
    if (popup) popup.opener = null
    setBusy(true)
    setError('')
    try {
      const code = await api<LoginCode>(endpoint, json('POST', { invite }))
      generation.current++
      setRevision(generation.current)
      setLink(code.url)
      setWaiting(true)
      popup?.location.replace(code.url)
    } catch (failure) {
      popup?.close()
      setError(errorText(failure))
    } finally {
      setBusy(false)
    }
  }

  async function cancel() {
    setBusy(true)
    try {
      await api<void>(endpoint, { method: 'DELETE' })
      generation.current++
      setRevision(generation.current)
      setLink('')
      setWaiting(false)
      setError(messageFor('login_cancelled'))
    } catch (failure) {
      setError(errorText(failure))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      {waiting && link ? (
        <a
          className="button button--telegram"
          href={link}
          target="_blank"
          rel="noreferrer"
        >
          <TelegramLoginLabel />
        </a>
      ) : (
        <button
          className="button button--telegram"
          disabled={busy}
          onClick={() => void begin()}
        >
          <TelegramLoginLabel />
        </button>
      )}
      {waiting && (
        <>
          <Notice>
            Нажми «Да, это я» у ежа в Telegram и вернись сюда. На вход есть 5
            минут.
          </Notice>
          <button
            className="button button--light"
            disabled={busy}
            onClick={() => void cancel()}
          >
            Отменить вход
          </button>
        </>
      )}
      {busy && <Notice>Проверяем вход…</Notice>}
      {error && <Notice error>{error}</Notice>}
    </div>
  )
}
