import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useEffectEvent,
  useRef,
  useState,
} from 'react'
import { useSceneBootstrap } from '../../scene/useSceneBootstrap'
import { SceneBoundary } from '../../scene/SceneBoundary'
import { useResource } from '../useResource'
import { BonusPlaylist } from './BonusPlaylist'
import {
  bonusPlaylistUrl,
  bonusSequence,
  bonusTrackUrl,
  type BonusTrack,
} from './bonusTracks'
import { MusicControls } from './MusicControls'
import { TrackCover } from './TrackCover'
import { tracks } from './tracks'
import {
  YouTubeScreen,
  type Playback,
  type VideoRequest,
} from './YouTubeScreen'
import { TrackCredits, YouTubeTracks } from './YouTubeTracks'
import type { YouTubePlayer } from './youtube'
import './music-dock.css'

const PlayerScene = lazy(() => import('../../scene/PlayerScene'))
const bonusUnavailable = 'Не удалось воспроизвести трек. Попробуйте ещё раз.'
const messages: Partial<Record<Playback, string>> = {
  manual: 'Нажмите кнопку воспроизведения на экране YouTube.',
  unavailable: 'Управлять видео можно на экране YouTube.',
  error: 'Видео не запустилось. Повторите попытку или откройте его на YouTube.',
}

export function MusicDock() {
  const { started, finish } = useSceneBootstrap(1)
  const [selected, setSelected] = useState(0)
  const [playlist, setPlaylist] = useState(false)
  const [video, setVideo] = useState<VideoRequest | null>(null)
  const [playback, setPlayback] = useState<Playback>('paused')
  const [bonus, setBonus] = useState(false)
  const [bonusVersion, setBonusVersion] = useState<string>()
  const [bonusPlaying, setBonusPlaying] = useState(false)
  const [bonusError, setBonusError] = useState('')
  const [model, setModel] = useState<'loading' | 'ready' | 'unavailable'>(
    'loading',
  )
  const youtube = useRef<YouTubePlayer>(null)
  const audio = useRef<HTMLAudioElement>(null)
  const attempt = useRef(0)
  const playButton = useRef<HTMLButtonElement>(null)
  const recentSkips = useRef<{ step: number; time: number }[]>([])
  const modelReady = useCallback(() => {
    setModel('ready')
    finish()
  }, [finish])
  const modelUnavailable = useCallback(() => {
    setModel('unavailable')
    finish()
  }, [finish])
  const bonusPlaylist = useResource<BonusTrack[]>(
    bonus ? bonusPlaylistUrl : null,
  )

  useEffect(() => {
    function pauseForParty() {
      if (!document.querySelector('dialog.celebration[open]')) return
      youtube.current?.pauseVideo()
      audio.current?.pause()
    }
    window.addEventListener('awards-party-visibility', pauseForParty)
    return () =>
      window.removeEventListener('awards-party-visibility', pauseForParty)
  }, [])

  const track = tracks[selected]
  const bonusTracks = bonusPlaylist.data ?? []
  const bonusTrack =
    bonusTracks.find(({ version }) => version === bonusVersion) ??
    bonusTracks[0]
  const playing = bonus
    ? bonusPlaying
    : playback === 'playing' || playback === 'loading'

  function leaveBonus() {
    attempt.current++
    const player = audio.current
    if (player?.hasAttribute('src')) {
      player.pause()
      player.removeAttribute('src')
      player.load()
    }
    setBonusPlaying(false)
    setBonus(false)
    setBonusVersion(undefined)
    setBonusError('')
  }

  function hideVideo() {
    youtube.current = null
    setVideo(null)
    setPlayback('paused')
  }

  function showVideo(index: number, autoplay: boolean) {
    leaveBonus()
    youtube.current = null
    setSelected(index)
    setVideo({ track: tracks[index], autoplay })
    setPlayback(autoplay ? 'loading' : 'paused')
  }

  function openBonus() {
    recentSkips.current = []
    hideVideo()
    setBonus(true)
    setPlaylist(true)
    playButton.current?.focus()
  }

  function closeBonus() {
    setPlaylist(false)
    leaveBonus()
  }

  function selectBonus(track: BonusTrack, autoplay: boolean) {
    const player = audio.current
    if (!player) return
    const id = ++attempt.current
    setBonusVersion(track.version)
    setBonusError('')
    const url = bonusTrackUrl(track.version)
    if (player.getAttribute('src') !== url || player.error) {
      player.src = url
      setBonusPlaying(false)
    }
    if (!autoplay) return
    void player.play().catch((reason: unknown) => {
      if (attempt.current !== id) return
      const blocked =
        reason instanceof DOMException && reason.name === 'NotAllowedError'
      setBonusError(
        blocked
          ? 'Нажмите кнопку воспроизведения на плеере.'
          : bonusUnavailable,
      )
    })
  }

  function togglePlayback() {
    recentSkips.current = []
    if (bonus) {
      const player = audio.current
      if (player && !player.paused) {
        attempt.current++
        player.pause()
      } else if (bonusTrack) {
        selectBonus(bonusTrack, true)
      } else {
        setPlaylist(true)
      }
    } else if (video && playing) {
      if (youtube.current) youtube.current.pauseVideo()
      else hideVideo()
    } else if (video && youtube.current && playback !== 'error') {
      youtube.current.playVideo()
    } else {
      showVideo(selected, true)
    }
  }

  function skip(step: number) {
    if (bonus) {
      if (!bonusTrack) return
      const current = bonusTracks.indexOf(bonusTrack)
      const next = (current + step + bonusTracks.length) % bonusTracks.length
      selectBonus(bonusTracks[next], bonusPlaying)
      return
    }
    const index = (selected + step + tracks.length) % tracks.length
    const time = performance.now()
    const presses = recentSkips.current
      .filter((press) => time - press.time <= 4000)
      .slice(1 - bonusSequence.length)
    presses.push({ step, time })
    recentSkips.current = presses
    if (bonusSequence.every((value, index) => presses[index]?.step === value)) {
      setSelected(index)
      openBonus()
      return
    }
    if (video) {
      showVideo(index, playing)
    } else {
      setSelected(index)
    }
  }

  const onShortcut = useEffectEvent((event: KeyboardEvent) => {
    if (event.defaultPrevented || event.repeat || event.isComposing) return
    if (
      event.code !== 'KeyJ' ||
      !event.altKey ||
      !event.shiftKey ||
      event.metaKey ||
      event.ctrlKey
    )
      return
    if (
      event.target instanceof Element &&
      event.target.closest(
        'input, textarea, select, [role="textbox"], [contenteditable]:not([contenteditable="false"])',
      )
    )
      return
    event.preventDefault()
    if (bonus) closeBonus()
    else openBonus()
  })

  useEffect(() => {
    const player = audio.current
    function onKeyDown(event: KeyboardEvent) {
      onShortcut(event)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      player?.pause()
    }
  }, [])

  return (
    <aside
      className="music-dock"
      aria-label="Музыкальный плеер"
      data-expanded={Boolean(video)}
      data-bonus={bonus}
      onKeyDown={(event) => {
        if (event.key !== 'Escape' || !(playlist || video || bonus)) return
        if (bonus) closeBonus()
        else if (playlist) setPlaylist(false)
        else hideVideo()
        playButton.current?.focus()
      }}
    >
      <div className="music-device" data-model={model}>
        <div className="music-device__model" aria-hidden="true">
          {started && model !== 'unavailable' && (
            <SceneBoundary onFailure={modelUnavailable}>
              <Suspense fallback={null}>
                <PlayerScene playing={playing} onReady={modelReady} />
              </Suspense>
            </SceneBoundary>
          )}
        </div>
        {model === 'unavailable' && (
          <span className="visually-hidden" role="status">
            3D-модель плеера недоступна на этом устройстве.
          </span>
        )}
        <div className="music-screen" id="music-device-screen">
          {video ? (
            <>
              <YouTubeScreen
                request={video}
                controller={youtube}
                onPlayback={setPlayback}
              />
              <TrackCredits track={track} />
              {messages[playback] && (
                <p className="music-screen__notice" role="status">
                  {messages[playback]}
                </p>
              )}
            </>
          ) : (
            <div className="music-screen__cover">
              <TrackCover
                key={bonus ? 'bonus' : track.video}
                video={bonus ? undefined : track.video}
              />
              <div aria-live="polite" className="music-screen__track">
                <strong>
                  {bonus
                    ? (bonusTrack?.title ?? 'Секретный плейлист')
                    : track.title}
                </strong>
                {bonus ? (
                  bonusTrack && <small>Секретный плейлист</small>
                ) : (
                  <small>{track.artist}</small>
                )}
              </div>
            </div>
          )}
          <audio
            ref={audio}
            hidden={!bonusVersion}
            preload="none"
            controls={Boolean(bonusVersion)}
            aria-label={bonusTrack?.title}
            onPlay={() => setBonusPlaying(true)}
            onPause={({ currentTarget }) =>
              setBonusPlaying(!currentTarget.paused)
            }
            onEnded={() => setBonusPlaying(false)}
            onPlaying={() => setBonusError('')}
            onError={({ currentTarget }) => {
              if (!currentTarget.error) return
              setBonusPlaying(false)
              setBonusError(bonusUnavailable)
            }}
          />
          {bonusError && bonus && (
            <p className="music-screen__notice" role="status">
              {bonusError}
            </p>
          )}
        </div>
        <MusicControls
          playing={playing}
          playlist={playlist}
          screen={Boolean(video)}
          bonus={bonus}
          onTogglePlayback={togglePlayback}
          onSkip={skip}
          playRef={playButton}
          onTogglePlaylist={() => {
            recentSkips.current = []
            setPlaylist(!playlist)
          }}
          onToggleScreen={() => {
            recentSkips.current = []
            if (bonus) closeBonus()
            else if (video) hideVideo()
            else showVideo(selected, false)
          }}
        />
      </div>
      <div
        id="music-dock-playlist"
        className="music-dock__panel"
        hidden={!playlist}
      >
        {bonus ? (
          <BonusPlaylist
            tracks={bonusPlaylist.data}
            selected={bonusTrack?.version}
            error={bonusPlaylist.error}
            onRetry={bonusPlaylist.refresh}
            onSelect={(item) => selectBonus(item, true)}
          />
        ) : (
          <YouTubeTracks
            selected={selected}
            onSelect={(index) => {
              recentSkips.current = []
              showVideo(index, true)
              setPlaylist(false)
              playButton.current?.focus()
            }}
          />
        )}
      </div>
    </aside>
  )
}
