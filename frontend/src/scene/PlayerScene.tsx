import { SceneActivity } from './SceneActivity'
import { Canvas, extend, useThree } from '@react-three/fiber'
import { useEffect, useMemo } from 'react'
import { MeshPhysicalMaterial, MeshStandardMaterial } from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const RoundedBox = extend(RoundedBoxGeometry)
const keys = [0, 1, 2, 3, 4]

function PlayerHousing({ playing }: { playing: boolean }) {
  const { width, height } = useThree((state) => state.size)
  const controlWidth = (width - 24) / keys.length
  const controlsY = -height / 2 + 32
  const visible = width >= 80 && height >= 50
  const controls = useMemo(
    () =>
      visible
        ? {
            back: new RoundedBoxGeometry(controlWidth - 8, 35, 7, 4, 3.4),
            front: new RoundedBoxGeometry(controlWidth - 11, 30, 8, 4, 4),
            backMaterial: new MeshStandardMaterial({
              color: '#3d7496',
              roughness: 0.37,
            }),
            frontMaterial: new MeshPhysicalMaterial({
              color: '#b9ecf8',
              roughness: 0.33,
              metalness: 0.18,
              clearcoat: 0.55,
            }),
          }
        : null,
    [controlWidth, visible],
  )

  useEffect(
    () => () => {
      if (!controls) return
      Object.values(controls).forEach((resource) => resource.dispose())
    },
    [controls],
  )

  if (!controls) return null

  return (
    <>
      <mesh position={[2, -2, -9]}>
        <RoundedBox args={[width - 8, height - 8, 24, 5, 11]} />
        <meshStandardMaterial
          color="#065284"
          roughness={0.29}
          metalness={0.32}
        />
      </mesh>
      <mesh position={[-1.4, 1.4, 1]}>
        <RoundedBox args={[width - 8, height - 8, 22, 6, 10.5]} />
        <meshPhysicalMaterial
          color="#56c5eb"
          roughness={0.34}
          metalness={0.21}
          clearcoat={0.75}
        />
      </mesh>
      <mesh position={[-3, 3, 11]}>
        <RoundedBox args={[width - 17, height - 15, 11, 5, 5]} />
        <meshPhysicalMaterial
          color="#80cbec"
          roughness={0.4}
          metalness={0.14}
          clearcoat={0.65}
        />
      </mesh>
      {keys.map((index) => (
        <group
          key={index}
          position={[
            -width / 2 + 12 + controlWidth * (index + 0.5),
            controlsY,
            15,
          ]}
        >
          <mesh
            position={[0, -0.5, 0]}
            geometry={controls.back}
            material={controls.backMaterial}
            dispose={null}
          />
          {index === 1 ? (
            <mesh position={[-0.8, 1, 5]} geometry={controls.front}>
              <meshPhysicalMaterial
                color={playing ? '#a4e266' : '#ccf57c'}
                roughness={0.33}
                metalness={0.18}
                clearcoat={0.55}
              />
            </mesh>
          ) : (
            <mesh
              position={[-0.8, 1, 5]}
              geometry={controls.front}
              material={controls.frontMaterial}
              dispose={null}
            />
          )}
        </group>
      ))}
    </>
  )
}

export default function PlayerScene({
  playing,
  onReady,
}: {
  playing: boolean
  onReady: () => void
}) {
  return (
    <Canvas
      orthographic
      frameloop="demand"
      camera={{ position: [0, 0, 240], near: 0.1, far: 550 }}
      dpr={[1, 1.5]}
      style={{ pointerEvents: 'none' }}
      onCreated={onReady}
    >
      <SceneActivity mode="demand" />
      <hemisphereLight args={['#f5fcff', '#226182', 1.5]} />
      <directionalLight
        color="#efffff"
        position={[-135, 145, 105]}
        intensity={2.25}
      />
      <directionalLight
        color="#74aaff"
        position={[165, -70, 65]}
        intensity={0.85}
      />
      <PlayerHousing playing={playing} />
    </Canvas>
  )
}
