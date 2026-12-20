import { lazy, Suspense, useEffect, useState } from 'react'
import { api } from './api'
import { useSite } from './SiteContext'
import type { Bonus } from './types'
import { useResource } from './useResource'

const Celebration = lazy(() => import('./Celebration'))

export function BonusReward({
  onOpenChange,
}: {
  onOpenChange: (open: boolean) => void
}) {
  const { session } = useSite()
  const user = session.data?.user
  const reward = useResource<Bonus>(user?.can_vote ? '/api/bonus' : null)
  const [open, setOpen] = useState(false)
  const [earned, setEarned] = useState<Bonus | null>(null)
  const refresh = reward.refresh
  useEffect(() => () => onOpenChange(false), [onOpenChange])
  function close() {
    setOpen(false)
    onOpenChange(false)
  }

  useEffect(() => {
    let active = true
    function saved(event: Event) {
      refresh()
      if (!(event as CustomEvent<boolean>).detail) return
      void api<Bonus>('/api/bonus')
        .then((result) => {
          if (!active || !result.eligible) return
          setEarned(result)
          setOpen(true)
          onOpenChange(true)
        })
        .catch(() => {
          /* The bonus button retries the request. */
        })
    }
    window.addEventListener('awards-vote-saved', saved)
    return () => {
      active = false
      window.removeEventListener('awards-vote-saved', saved)
    }
  }, [refresh, onOpenChange])

  const bonus = earned ?? reward.data
  if (!user?.can_vote) return null
  return (
    <>
      {reward.data?.eligible && (
        <button
          type="button"
          className="button bonus-reopen"
          onClick={() => {
            void api<Bonus>('/api/bonus')
              .then((result) => {
                refresh()
                if (!result.eligible) return
                setEarned(result)
                setOpen(true)
                onOpenChange(true)
              })
              .catch(refresh)
          }}
        >
          бонус
        </button>
      )}
      {open && bonus?.eligible && (
        <Suspense
          fallback={
            <div className="bonus-loading" role="status">
              Ёж собирает праздник…
              <button type="button" className="button" onClick={close}>
                Закрыть праздник
              </button>
            </div>
          }
        >
          <Celebration bonus={bonus} onClose={close} />
        </Suspense>
      )}
    </>
  )
}
