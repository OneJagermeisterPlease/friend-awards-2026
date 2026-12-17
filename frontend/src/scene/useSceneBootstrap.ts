import { useCallback, useEffect, useRef, useState } from 'react'

type Job = {
  priority: number
  start: () => void
  cancelled: boolean
  release: () => void
}
const queue: Job[] = []
let busy = false
let bootstrapped = false

function next() {
  if (busy) return
  if (!bootstrapped) {
    busy = true
    const poster = document.querySelector<HTMLImageElement>('.globe__poster')
    // Сначала декодируем LCP-картинку и показываем текст с нужным шрифтом.
    void Promise.allSettled([
      document.fonts.ready,
      poster?.decode() ?? Promise.resolve(),
    ]).then(() => {
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          setTimeout(() => {
            bootstrapped = true
            busy = false
            next()
          }, 0)
        })
      })
    })
    return
  }
  queue.sort((a, b) => a.priority - b.priority)
  const job = queue.shift()
  if (!job) return
  if (job.cancelled) return next()
  busy = true
  let released = false
  job.release = () => {
    if (released) return
    released = true
    busy = false
    next()
  }
  // Даём браузеру показать DOM перед созданием следующего WebGL-контекста.
  requestAnimationFrame(() => {
    setTimeout(() => {
      if (job.cancelled) job.release()
      else job.start()
    }, 0)
  })
}

export function useSceneBootstrap(priority = 0) {
  const [started, setStarted] = useState(false)
  const jobRef = useRef<Job | null>(null)
  const finish = useCallback(() => jobRef.current?.release(), [])
  useEffect(() => {
    const entry: Job = {
      priority,
      start: () => setStarted(true),
      cancelled: false,
      release: () => {},
    }
    jobRef.current = entry
    queue.push(entry)
    next()
    return () => {
      entry.cancelled = true
      entry.release()
    }
  }, [priority])
  return { started, finish }
}
