import { useState, type FormEvent } from 'react'
import { api, errorText, json } from '../api'
import { Notice } from '../ui'
import { useResource } from '../useResource'
import './access-list.css'

type Entry = {
  id: number
  display_username: string
  telegram_id: string | null
  is_admin: boolean
}

export function AccessList() {
  const resource = useResource<Entry[]>('/api/admin/access')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function mutate(path: string, method: string, payload?: unknown) {
    setBusy(true)
    setError('')
    try {
      await api(path, json(method, payload))
      resource.refresh()
      return true
    } catch (failure) {
      setError(errorText(failure))
      return false
    } finally {
      setBusy(false)
    }
  }
  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    if (
      await mutate('/api/admin/access', 'POST', {
        username: data.get('username'),
        is_admin: data.has('is_admin'),
      })
    )
      form.reset()
  }
  return (
    <section className="panel stack">
      <h2>Доступ через Telegram</h2>
      <p>
        При первом входе юзернейм привяжется к человеку. После смены юзернейма
        доступ останется у него.
      </p>
      <form className="form" onSubmit={(event) => void add(event)}>
        <label>
          Telegram-юзернейм
          <input
            name="username"
            autoComplete="off"
            spellCheck={false}
            required
            maxLength={33}
            disabled={busy}
          />
        </label>
        <label className="access-role">
          <input type="checkbox" name="is_admin" disabled={busy} />{' '}
          Администратор
        </label>
        <button className="button" disabled={busy}>
          {busy ? 'Сохраняем…' : 'Добавить в список'}
        </button>
      </form>
      {(error || resource.error) && (
        <Notice error>{error || resource.error}</Notice>
      )}
      {!resource.data && !resource.error && <Notice>Загружаем список…</Notice>}
      {resource.data?.map((entry) => (
        <article className="panel stack" key={entry.id}>
          <h3 style={{ overflowWrap: 'anywhere' }}>
            @{entry.display_username}
          </h3>
          <p>
            {entry.telegram_id
              ? `Привязан id ${entry.telegram_id}`
              : 'Ещё не входил'}
            {entry.is_admin ? ' · администратор' : ''}
          </p>
          <div className="actions">
            <button
              className="button button--light"
              disabled={busy}
              onClick={() => {
                if (
                  window.confirm(`Изменить права @${entry.display_username}?`)
                )
                  void mutate(`/api/admin/access/${entry.id}`, 'PATCH', {
                    is_admin: !entry.is_admin,
                  })
              }}
            >
              {entry.is_admin
                ? 'Снять права администратора'
                : 'Сделать администратором'}
            </button>
            <button
              className="button button--light"
              disabled={busy}
              onClick={() => {
                if (
                  window.confirm(
                    `Убрать @${entry.display_username} из списка? Доступ закроется сразу.`,
                  )
                )
                  void mutate(`/api/admin/access/${entry.id}`, 'DELETE')
              }}
            >
              Убрать из списка
            </button>
          </div>
        </article>
      ))}
    </section>
  )
}
