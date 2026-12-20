import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import hedgehog from '../assets/hedgehog-host.webp'
import { useReducedMotion } from '../scene/useReducedMotion'
import { SceneBoundary } from '../scene/SceneBoundary'
import type { Bonus } from './types'
import './celebration.css'

const HedgehogParty = lazy(() => import('../scene/HedgehogParty'))

export default function Celebration({
  bonus,
  onClose,
}: {
  bonus: Bonus
  onClose: () => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const reduced = useReducedMotion()
  const [failed, setFailed] = useState(false)
  const [paused, setPaused] = useState(false)
  const [videoError, setVideoError] = useState(false)
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null
    const node = dialog.current
    node?.showModal()
    window.dispatchEvent(new Event('awards-party-visibility'))
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    // Pause the site's audio while the reward video is open.
    document
      .querySelectorAll<HTMLMediaElement>('audio, video')
      .forEach((media) => media.pause())
    return () => {
      node?.close()
      window.dispatchEvent(new Event('awards-party-visibility'))
      document.body.style.overflow = overflow
      previous?.focus()
    }
  }, [])
  return (
    <dialog
      ref={dialog}
      className="celebration"
      aria-labelledby="bonus-title"
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
    >
      <div className="celebration__stage" aria-hidden="true">
        {reduced || failed ? (
          <div className="celebration__still">
            {Array.from({ length: 9 }, (_, i) => (
              <img key={i} src={hedgehog} alt="" width="120" height="120" />
            ))}
          </div>
        ) : (
          <SceneBoundary onFailure={() => setFailed(true)}>
            <Suspense
              fallback={<img src={hedgehog} alt="" width="160" height="160" />}
            >
              <HedgehogParty
                paused={paused}
                onFailure={() => setFailed(true)}
              />
            </Suspense>
          </SceneBoundary>
        )}
      </div>
      <div className="celebration__content">
        <header className="panel celebration__heading">
          <h1 id="bonus-title">Все пьедесталы твои!</h1>
          <p>
            Еж Еблан одобряет: топ-3 во всех номинациях на месте. Иголки в пляс,
            это твой праздник!
          </p>
          <div className="actions">
            <button
              type="button"
              className="button"
              autoFocus
              onClick={onClose}
            >
              Закрыть праздник
            </button>
            {!reduced && !failed && (
              <button
                type="button"
                className="button button--light"
                onClick={() => setPaused(!paused)}
              >
                {paused ? 'Продолжить танец' : 'Пауза танца'}
              </button>
            )}
          </div>
        </header>
        {bonus.video_url ? (
          <section
            className="panel celebration__video"
            aria-label="Бонусное видео"
          >
            <video
              src={bonus.video_url}
              controls
              playsInline
              preload="metadata"
              onPlay={() => setPaused(true)}
              onError={() => setVideoError(true)}
              aria-label="Бонус от Ежа Еблана"
            />
            {videoError && (
              <p role="status">
                Видео не загрузилось. Закрой праздник и нажми «бонус», чтобы
                попробовать снова.
              </p>
            )}
          </section>
        ) : (
          <p className="panel celebration__message">
            Еж Еблан: ты красавчик, все топ-3 собраны. Лови танец праздничных
            иголок!
          </p>
        )}
      </div>
    </dialog>
  )
}
