import { useState } from 'react'
import { api, errorText } from '../api'
import { useResource } from '../useResource'
import { Notice } from '../ui'

type Status = { uploaded: boolean; size: number; limit: number }

export function AdminBonus() {
  const resource = useResource<Status>('/api/admin/bonus')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  async function upload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    const file = data.get('file')
    if (!(file instanceof File) || !file.size) {
      setError('Выбери видео.')
      return
    }
    if (file.size > (resource.data?.limit ?? 50 * 1024 * 1024)) {
      setError('Файл превышает лимит 50 МБ.')
      return
    }
    setBusy(true)
    setError('')
    setMessage('')
    try {
      resource.update(
        await api<Status>('/api/admin/bonus', { method: 'PUT', body: data }),
      )
      form.reset()
      setMessage('Бонусное видео загружено.')
    } catch (error) {
      setError(errorText(error))
    } finally {
      setBusy(false)
    }
  }
  async function remove() {
    if (!window.confirm('Удалить бонусное видео? Танец ёжиков останется.'))
      return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await api('/api/admin/bonus', { method: 'DELETE' })
      resource.refresh()
      setMessage('Видео удалено.')
    } catch (error) {
      setError(errorText(error))
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="panel stack">
      <h2>Бонус за все топ-3</h2>
      <p>
        MP4 с H.264 и AAC или WebM, до 50 МБ. Видео откроется только тем, кто
        сохранил три места во всех номинациях. Для этого в каждой номинации
        нужно минимум три претендента. Без видео остаётся танец ёжиков.
      </p>
      {resource.data?.uploaded && (
        <p>
          Видео загружено: {(resource.data.size / 1024 / 1024).toFixed(1)} МБ.
        </p>
      )}
      <form className="stack" onSubmit={upload}>
        <label>
          Бонусное видео
          <input
            type="file"
            name="file"
            accept="video/mp4,video/webm,.mp4,.webm"
            required
            disabled={busy}
          />
        </label>
        <button className="button" disabled={busy}>
          {busy ? 'Загружаем…' : 'Загрузить видео'}
        </button>
      </form>
      {resource.data?.uploaded && (
        <button
          type="button"
          className="button button--light"
          disabled={busy}
          onClick={() => void remove()}
        >
          Удалить видео
        </button>
      )}
      {(error || resource.error) && (
        <Notice error>{error || resource.error}</Notice>
      )}
      {message && <Notice>{message}</Notice>}
    </section>
  )
}
