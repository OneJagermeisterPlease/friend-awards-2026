import {
  lazy,
  Suspense,
  useCallback,
  useRef,
  useState,
  type PointerEvent,
} from 'react'
import globePoster from '../assets/globe-still.webp'
import { useSceneBootstrap } from './useSceneBootstrap'
import { SceneBoundary } from './SceneBoundary'
import { useReducedMotion } from './useReducedMotion'

const GlobeScene = lazy(() => import('./GlobeScene'))
const description = 'Ёж в стеклянном шаре со снегом и ёлкой'
const restingPoint = { x: 0, y: 0 }

function GlobePoster({ alt = '' }: { alt?: string }) {
  return (
    <img
      className="globe__poster"
      src={globePoster}
      alt={alt}
      width={630}
      height={629}
    />
  )
}

export function CoverGlobe() {
  const still = useReducedMotion()

  return still ? (
    <div className="globe">
      <GlobePoster alt={description} />
    </div>
  ) : (
    <InteractiveGlobe />
  )
}

function InteractiveGlobe() {
  const [status, setStatus] = useState<'loading' | 'ready' | 'unavailable'>(
    'loading',
  )
  const { started, finish } = useSceneBootstrap()
  const mouse = useRef(restingPoint)
  const redraw = useRef<(() => void) | null>(null)
  const registerRedraw = useCallback((render: (() => void) | null) => {
    redraw.current = render
  }, [])
  const ready = status === 'ready'
  const markReady = useCallback(() => {
    setStatus('ready')
    finish()
  }, [finish])
  const markUnavailable = useCallback(() => {
    setStatus('unavailable')
    finish()
  }, [finish])

  function move(event: PointerEvent<HTMLDivElement>) {
    if (!ready || event.pointerType === 'touch') return
    const rect = event.currentTarget.getBoundingClientRect()
    mouse.current = {
      x: (2 * (event.clientX - rect.left)) / rect.width - 1,
      y: (2 * (event.clientY - rect.top)) / rect.height - 1,
    }
    redraw.current?.()
  }

  function reset() {
    mouse.current = restingPoint
    redraw.current?.()
  }

  return (
    <>
      <div
        className="globe"
        data-live={ready ? '' : undefined}
        role="img"
        aria-label={description}
        onPointerMove={move}
        onPointerLeave={reset}
        onPointerCancel={reset}
      >
        {!ready && <GlobePoster />}
        {started && status !== 'unavailable' && (
          <SceneBoundary onFailure={markUnavailable}>
            <Suspense fallback={null}>
              <GlobeScene
                mouse={mouse}
                registerRedraw={registerRedraw}
                onReady={markReady}
                onUnavailable={markUnavailable}
              />
            </Suspense>
          </SceneBoundary>
        )}
      </div>
      <span className="visually-hidden" role="status">
        {status === 'unavailable' && '3D недоступно. Показываем изображение.'}
      </span>
    </>
  )
}
