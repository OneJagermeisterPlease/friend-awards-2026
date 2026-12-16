import { SceneActivity } from './SceneActivity'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { useEffect, useRef, type RefObject } from 'react'
import { MathUtils, type Group } from 'three'
import WebGL from 'three/addons/capabilities/WebGL.js'
import { HostModel } from './HostModel'

type HostSceneProps = {
  onAir: boolean
  pointer: RefObject<{ x: number; y: number }>
  registerRedraw: (redraw: (() => void) | null) => void
  onReady: () => void
  onUnavailable: () => void
}

const supported = WebGL.isWebGL2Available()

function HostContent({
  onAir,
  pointer,
  registerRedraw,
  onReady,
  onUnavailable,
}: HostSceneProps) {
  const model = useRef<Group>(null)
  const { gl, invalidate } = useThree()

  useEffect(() => {
    registerRedraw(invalidate)
    gl.domElement.addEventListener('webglcontextlost', onUnavailable)
    onReady()
    return () => {
      registerRedraw(null)
      gl.domElement.removeEventListener('webglcontextlost', onUnavailable)
    }
  }, [gl, invalidate, registerRedraw, onReady, onUnavailable])

  useFrame((_, delta) => {
    if (!model.current) return
    const { rotation } = model.current
    const pitch = -pointer.current.y * 0.13
    const yaw = -0.16 + pointer.current.x * 0.34
    const step = Math.min(delta || 1 / 60, 1 / 30)
    rotation.x = MathUtils.damp(rotation.x, pitch, 11, step)
    rotation.y = MathUtils.damp(rotation.y, yaw, 11, step)
    if (Math.abs(rotation.x - pitch) + Math.abs(rotation.y - yaw) > 0.001)
      invalidate()
  })

  return (
    <group ref={model} rotation={[0, -0.16, 0]}>
      <HostModel onAir={onAir} />
    </group>
  )
}

export default function HostScene(props: HostSceneProps) {
  const { onUnavailable } = props

  useEffect(() => {
    if (!supported) onUnavailable()
  }, [onUnavailable])

  if (!supported) return null

  return (
    <Canvas
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
      frameloop="demand"
      camera={{ position: [0.26, 0.56, 3.82], fov: 36 }}
      dpr={[1, 1.5]}
      gl={{ alpha: true, antialias: true }}
      onError={onUnavailable}
    >
      <SceneActivity mode="demand" />
      <hemisphereLight args={['#fff8e7', '#448db4', 2]} />
      <directionalLight position={[-3, 5, 5]} color="#ffefe1" intensity={3} />
      <directionalLight position={[4, 2, -3]} color="#9cefff" intensity={2.2} />
      <HostContent {...props} />
    </Canvas>
  )
}
