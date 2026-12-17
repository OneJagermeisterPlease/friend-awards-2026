import { SceneActivity } from './SceneActivity'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { useEffect, useMemo, useRef, useState } from 'react'
import type { Group, Mesh } from 'three'
import { createBubbleResources } from './bubbleResources'
import { BubbleSplash } from './BubbleSplash'

const starts = [
  [0.07, 0.23, 39, 38, 29],
  [0.37, 0.13, 18, -58, -35],
  [0.83, 0.19, 27, -43, 41],
  [0.92, 0.49, 43, -30, -35],
  [0.51, 0.72, 20, 53, -42],
  [0.19, 0.78, 28, -41, 28],
  [0.69, 0.88, 30, -31, -45],
  [0.04, 0.6, 16, 55, 48],
  [0.56, 0.34, 15, 42, -49],
  [0.31, 0.94, 21, 33, 41],
]

const interactive =
  'a, button, input, select, textarea, label, summary, audio, video, [role="button"], .music-dock'
const popDuration = 0.55
const respawnAfter = 2.3

function bound(value: number, limit: number) {
  return Math.max(-limit, Math.min(limit, value))
}

function BubbleField() {
  const size = useThree((state) => state.size)
  const [bubbles] = useState(() =>
    starts.map(([startX, startY, radius, vx, vy]) => ({
      startX,
      startY,
      radius,
      vx,
      vy,
      x: 0,
      y: 0,
      popped: null as number | null,
    })),
  )
  const groups = useRef<(Group | null)[]>([])
  const shells = useRef<(Mesh | null)[]>([])
  const splashes = useRef<(Group | null)[]>([])
  const viewport = useRef({ width: 0, height: 0 })
  const resources = useMemo(() => createBubbleResources(), [])

  useEffect(() => () => resources.dispose(), [resources])

  useFrame((_, delta) => {
    const elapsed = Math.min(delta, 0.04)
    const { width, height } = size
    const previous = viewport.current
    const radiusScale = width < 600 ? 0.7 : 1

    bubbles.forEach((bubble, index) => {
      const group = groups.current[index]
      const shell = shells.current[index]
      const splash = splashes.current[index]
      if (!group || !shell || !splash) return
      const radius = bubble.radius * radiusScale
      const horizontal = Math.max(0, width / 2 - radius)
      const vertical = Math.max(0, height / 2 - radius)
      if (!previous.width || !previous.height) {
        bubble.x = (bubble.startX - 0.5) * width
        bubble.y = (0.5 - bubble.startY) * height
      } else if (previous.width !== width || previous.height !== height) {
        bubble.x *= width / previous.width
        bubble.y *= height / previous.height
      }

      if (bubble.popped === null) {
        const x = bubble.x + bubble.vx * elapsed
        const y = bubble.y + bubble.vy * elapsed
        if (x > horizontal || x < -horizontal) bubble.vx = -bubble.vx
        if (y > vertical || y < -vertical) bubble.vy = -bubble.vy
        bubble.x = bound(x, horizontal)
        bubble.y = bound(y, vertical)
      } else {
        bubble.popped += elapsed
        if (bubble.popped >= respawnAfter) bubble.popped = null
      }

      group.position.set(bubble.x, bubble.y, 0)
      group.scale.setScalar(radius)
      shell.visible = bubble.popped === null
      splash.visible = bubble.popped !== null && bubble.popped < popDuration
      if (splash.visible && bubble.popped !== null) {
        const progress = bubble.popped / popDuration
        splash.scale.setScalar(0.82 + progress * 0.95)
        splash.children.forEach((drop) => {
          drop.scale.setScalar((1 - progress) ** 1.4)
        })
      }
    })
    if (previous.width !== width || previous.height !== height) {
      viewport.current = { width, height }
    }
  })

  useEffect(() => {
    function pop(event: MouseEvent) {
      if (event.defaultPrevented || event.detail === 0) return
      if (event.target instanceof Element && event.target.closest(interactive))
        return
      const { width, height } = viewport.current
      const x = event.clientX - width / 2
      const y = height / 2 - event.clientY
      const radiusScale = width < 600 ? 0.7 : 1
      for (let index = bubbles.length - 1; index >= 0; index--) {
        const bubble = bubbles[index]
        if (bubble.popped !== null) continue
        if (
          Math.hypot(bubble.x - x, bubble.y - y) <=
          bubble.radius * radiusScale
        ) {
          bubble.popped = 0
          break
        }
      }
    }
    window.addEventListener('click', pop)
    return () => window.removeEventListener('click', pop)
  }, [bubbles])

  return bubbles.map((_, index) => (
    <group
      key={index}
      ref={(group) => {
        groups.current[index] = group
      }}
    >
      <mesh
        ref={(mesh) => {
          shells.current[index] = mesh
        }}
        geometry={resources.shell}
        material={resources.material}
        dispose={null}
      />
      <group
        ref={(group) => {
          splashes.current[index] = group
        }}
        visible={false}
      >
        <BubbleSplash resources={resources.splash} />
      </group>
    </group>
  ))
}

export default function BubbleScene({ onReady }: { onReady: () => void }) {
  return (
    <Canvas
      orthographic
      frameloop="never"
      style={{ pointerEvents: 'none' }}
      camera={{ position: [0, 0, 140], near: 0.1, far: 300 }}
      dpr={[1, 1.5]}
    >
      <SceneActivity onReady={onReady} />
      <BubbleField />
    </Canvas>
  )
}
