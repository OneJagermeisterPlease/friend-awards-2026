import { TrackCover } from './TrackCover'
import { tracks, youtubeLink, type Track } from './tracks'

export function YouTubeTracks({
  selected,
  onSelect,
}: {
  selected: number
  onSelect: (index: number) => void
}) {
  return (
    <div className="music-dock__tracks" role="group" aria-label="Треки YouTube">
      {tracks.map((track, index) => (
        <button
          type="button"
          key={track.video}
          className="music-dock__track"
          aria-pressed={index === selected}
          onClick={() => onSelect(index)}
        >
          <TrackCover video={track.video} loading="lazy" />
          <span>{track.title}</span>
        </button>
      ))}
    </div>
  )
}

export function TrackCredits({ track }: { track: Track }) {
  return (
    <div className="music-dock__credits">
      {track.isrc ? (
        <span>
          <a
            href={`https://incompetech.com/music/royalty-free/index.html?isrc=${track.isrc}`}
          >
            {track.artist}
          </a>
          {' · '}
          <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
        </span>
      ) : (
        <span>{track.artist}</span>
      )}
      <a href={youtubeLink(track.video)} target="_blank" rel="noreferrer">
        Открыть на YouTube
      </a>
    </div>
  )
}
