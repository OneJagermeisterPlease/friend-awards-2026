import { useCallback, useEffect, useState } from 'react'
import { api, errorText } from './api'

type ResourceState<T> = {
  url: string
  data?: T
  receivedAt?: number
  error?: string
}

export function useResource<T>(url: string | null, poll = 0) {
  const [state, setState] = useState<ResourceState<T>>()
  const [version, setVersion] = useState(0)
  const refresh = useCallback(() => setVersion((number) => number + 1), [])
  const update = useCallback(
    (data: T) => {
      if (!url) return
      setState({ url, data })
      refresh()
    },
    [url, refresh],
  )

  useEffect(() => {
    if (!url) return
    const requestUrl = url
    const controller = new AbortController()
    let pending = false
    async function fetchResource() {
      if (pending || (poll && document.visibilityState === 'hidden')) return
      pending = true
      try {
        const data = await api<T>(requestUrl, { signal: controller.signal })
        if (!controller.signal.aborted) {
          setState({ url: requestUrl, data, receivedAt: performance.now() })
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setState((previous) => ({
            ...(previous?.url === requestUrl ? previous : {}),
            url: requestUrl,
            error: errorText(error),
          }))
        }
      } finally {
        pending = false
      }
    }
    void fetchResource()
    function resume() {
      if (document.visibilityState === 'visible') void fetchResource()
    }
    if (poll) document.addEventListener('visibilitychange', resume)
    const timer = poll ? window.setInterval(fetchResource, poll) : undefined
    return () => {
      controller.abort()
      if (poll) document.removeEventListener('visibilitychange', resume)
      if (timer !== undefined) window.clearInterval(timer)
    }
  }, [url, version, poll])

  return { ...(state?.url === url ? state : {}), refresh, update }
}
