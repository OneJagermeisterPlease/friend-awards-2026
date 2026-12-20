import { useState } from 'react'
import hedgehog from '../assets/hedgehog-host.webp'
import { useSite } from './SiteContext'
import './celebration.css'

export function WelcomeToast() {
  const { session } = useSite()
  const welcome = session.data?.welcome
  const [dismissed, setDismissed] = useState(() => {
    try {
      return sessionStorage.getItem('awards-welcome')
    } catch {
      return null
    }
  })
  if (!welcome || welcome.id === dismissed) return null
  return (
    <aside className="welcome-toast panel" aria-label="Приветствие Ежа Еблана">
      <img src={hedgehog} alt="" width="72" height="72" />
      <p role="status">{welcome.text}</p>
      <button
        type="button"
        className="button button--light"
        aria-label="Закрыть приветствие"
        onClick={() => {
          setDismissed(welcome.id)
          try {
            sessionStorage.setItem('awards-welcome', welcome.id)
          } catch {
            /* Storage may be disabled. */
          }
        }}
      >
        ×
      </button>
    </aside>
  )
}
