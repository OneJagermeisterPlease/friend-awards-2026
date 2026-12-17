import { lazy, Suspense, useEffect, useState } from 'react'
import { useSceneBootstrap } from './useSceneBootstrap'
import { SceneBoundary } from './SceneBoundary'
import { useReducedMotion } from './useReducedMotion'
import './viewport-bubbles.css'

const BubbleScene = lazy(() => import('./BubbleScene'))

export function ViewportBubbles() {
  const reduced = useReducedMotion()
  const { started, finish } = useSceneBootstrap(2)
  const [unavailable, setUnavailable] = useState(false)

  useEffect(() => {
    if (reduced) finish()
  }, [reduced, started, finish])

  if (reduced) return null

  return (
    <div className="viewport-bubbles">
      {unavailable ? (
        <span className="visually-hidden" role="status">
          3D-пузырьки недоступны на этом устройстве.
        </span>
      ) : started ? (
        <div className="viewport-bubbles__scene" aria-hidden="true">
          <SceneBoundary
            onFailure={() => {
              setUnavailable(true)
              finish()
            }}
          >
            <Suspense fallback={null}>
              <BubbleScene onReady={finish} />
            </Suspense>
          </SceneBoundary>
        </div>
      ) : null}
    </div>
  )
}
