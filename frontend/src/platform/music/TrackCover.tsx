import { useState } from 'react'
import fallback from '../../assets/winter-valley.webp'

export function TrackCover({
  video,
  loading = 'eager',
}: {
  video?: string
  loading?: 'eager' | 'lazy'
}) {
  const [unavailable, setUnavailable] = useState(false)

  return (
    <img
      alt=""
      width={320}
      height={180}
      loading={loading}
      decoding="async"
      src={
        video && !unavailable
          ? `https://i.ytimg.com/vi/${video}/mqdefault.jpg`
          : fallback
      }
      referrerPolicy="no-referrer"
      onError={() => setUnavailable(true)}
    />
  )
}
