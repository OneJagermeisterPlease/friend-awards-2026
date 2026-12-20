import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Color, DynamicDrawUsage, Object3D, type InstancedMesh } from 'three'
import hedgehog from '../assets/hedgehog-host.webp'
import { partyBatches } from './partyGeometry'
import { SceneActivity } from './SceneActivity'

const capacity = 28
const confettiCount = 140
const colors = ['#caff64', '#39cdf5', '#ffffff', '#ffb7d5', '#ffdc6b'].map(
  (c) => new Color(c),
)

function Dancers() {
  const meshes = useRef<(InstancedMesh | null)[]>([])
  const confetti = useRef<InstancedMesh>(null)
  const { viewport } = useThree()
  const [dummy] = useState(() => new Object3D())
  const time = useRef(0)
  const count = useRef(capacity)
  const slow = useRef(1 / 60)
  const lastAdjustment = useRef(0)
  useEffect(() => {
    const mesh = confetti.current
    if (!mesh) return
    for (let i = 0; i < confettiCount; i++)
      mesh.setColorAt(i, colors[i % colors.length])
    mesh.instanceColor!.needsUpdate = true
  }, [])
  useFrame((_, delta) => {
    time.current += Math.min(delta, 0.05)
    const t = time.current
    slow.current = slow.current * 0.9 + Math.min(delta, 0.1) * 0.1
    if (slow.current > 1 / 35 && t - lastAdjustment.current > 1) {
      count.current = Math.max(8, count.current - 4)
      lastAdjustment.current = t
    }
    const active = Math.min(count.current, viewport.width < 7 ? 12 : capacity)
    const columns = viewport.width < 7 ? 3 : 7
    const rows = Math.ceil(active / columns)
    for (let i = 0; i < active; i++) {
      const phase = t * 2.7 + i * 1.31
      const row = Math.floor(i / columns)
      dummy.position.set(
        (((i % columns) + 0.5) / columns) * viewport.width - viewport.width / 2,
        ((row + 0.5) / rows) * viewport.height -
          viewport.height / 2 +
          Math.abs(Math.sin(phase)) * 0.4,
        -1,
      )
      dummy.rotation.set(
        Math.sin(phase) * 0.16,
        phase * 0.65,
        Math.cos(phase) * 0.22,
      )
      dummy.scale.setScalar(Math.min(0.62, viewport.width / columns / 1.9))
      dummy.updateMatrix()
      for (const mesh of meshes.current) mesh?.setMatrixAt(i, dummy.matrix)
    }
    for (const mesh of meshes.current) {
      if (mesh) {
        mesh.count = active
        mesh.instanceMatrix.needsUpdate = true
      }
    }
    const mesh = confetti.current
    if (!mesh) return
    for (let i = 0; i < confettiCount; i++) {
      dummy.position.set(
        (((i * 0.61803) % 1) - 0.5) * viewport.width,
        viewport.height / 2 - ((t * 0.65 + i * 0.371) % viewport.height),
        0,
      )
      dummy.rotation.set(t + i, t * 0.7, i + t * 0.8)
      dummy.scale.set(0.035, 0.08, 1)
      dummy.updateMatrix()
      mesh.setMatrixAt(i, dummy.matrix)
    }
    mesh.instanceMatrix.needsUpdate = true
  })
  return (
    <>
      {partyBatches.map(({ geometry, material }, i) => (
        <instancedMesh
          key={i}
          ref={(mesh) => {
            meshes.current[i] = mesh
          }}
          args={[geometry, material, capacity]}
          frustumCulled={false}
          dispose={null}
          onUpdate={(mesh) => mesh.instanceMatrix.setUsage(DynamicDrawUsage)}
        />
      ))}
      <instancedMesh
        ref={confetti}
        args={[undefined, undefined, confettiCount]}
        frustumCulled={false}
        onUpdate={(mesh) => mesh.instanceMatrix.setUsage(DynamicDrawUsage)}
      >
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial side={2} />
      </instancedMesh>
    </>
  )
}

export default function HedgehogParty({
  paused,
  onFailure,
}: {
  paused: boolean
  onFailure: () => void
}) {
  const [ready, setReady] = useState(false)
  const finish = useCallback(() => setReady(true), [])
  return (
    <Canvas
      dpr={1}
      camera={{ position: [0, 0, 10], fov: 45 }}
      gl={{ antialias: false, alpha: true, powerPreference: 'low-power' }}
      fallback={<img src={hedgehog} alt="" width="160" height="160" />}
      onCreated={({ gl }) => {
        gl.domElement.addEventListener('webglcontextlost', onFailure, {
          once: true,
        })
      }}
    >
      <ambientLight intensity={1.7} />
      <directionalLight position={[3, 5, 6]} intensity={2.5} />
      <Dancers />
      <SceneActivity
        mode={paused ? 'demand' : 'always'}
        party
        onReady={ready ? undefined : finish}
      />
    </Canvas>
  )
}
