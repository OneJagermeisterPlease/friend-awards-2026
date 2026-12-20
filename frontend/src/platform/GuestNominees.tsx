import { Link } from 'react-router-dom'
import { TelegramLoginLabel } from './ui'

export function GuestNominees({ next = '/nominations' }: { next?: string }) {
  return (
    <section className="panel stack login" aria-label="Претенденты">
      <h2>Претенденты ждут тебя</h2>
      <p>войди через Telegram, чтобы увидеть претендентов</p>
      <Link
        className="button button--light button--telegram"
        to={`/login?next=${encodeURIComponent(next)}`}
      >
        <TelegramLoginLabel />
      </Link>
    </section>
  )
}
