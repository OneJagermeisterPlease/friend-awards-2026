import { memo, useLayoutEffect, useRef } from 'react'
import { Matrix4, type InstancedMesh } from 'three'
import { Hedgehog } from './Hedgehog'

const snowPositions = [
  [-0.98, 0.26, 0.03],
  [-0.82, 0.62, -0.16],
  [-0.58, 0.89, 0.39],
  [-0.26, 0.92, -0.2],
  [0.04, 0.69, 0.53],
  [0.21, 1.07, 0.17],
  [0.59, 0.75, -0.44],
  [0.83, 0.43, 0.28],
  [0.65, 0.18, 0.63],
  [0.22, 0.05, 0.83],
  [-0.44, 0.32, 0.78],
  [-0.64, -0.25, 0.64],
] as const

const pineLayers = [
  { height: 0.19, radius: 0.29, color: '#095c38' },
  { height: 0.39, radius: 0.24, color: '#168243' },
  { height: 0.59, radius: 0.18, color: '#249b55' },
]

function Snow() {
  const snow = useRef<InstancedMesh>(null)

  useLayoutEffect(() => {
    const mesh = snow.current
    if (!mesh) return
    const matrix = new Matrix4()
    snowPositions.forEach(([x, y, z], index) => {
      const radius = index % 3 === 0 ? 0.032 : 0.019
      matrix.makeScale(radius, radius, radius).setPosition(x, y, z)
      mesh.setMatrixAt(index, matrix)
    })
    mesh.instanceMatrix.needsUpdate = true
    mesh.computeBoundingSphere()
  }, [])

  return (
    <instancedMesh
      ref={snow}
      args={[undefined, undefined, snowPositions.length]}
    >
      <sphereGeometry args={[1, 8, 6]} />
      <meshBasicMaterial color="#f5ffff" />
    </instancedMesh>
  )
}

export const HedgehogGarden = memo(function HedgehogGarden() {
  return (
    <>
      <mesh position={[0, -0.91, 0]} scale={[1, 0.21, 1]}>
        <sphereGeometry args={[0.97, 40, 20]} />
        <meshStandardMaterial color="#c6ecff" roughness={0.72} />
      </mesh>
      <mesh position={[-0.24, -0.77, -0.1]} scale={[0.66, 0.09, 0.57]}>
        <sphereGeometry args={[0.95, 32, 20]} />
        <meshStandardMaterial color="#81bf27" roughness={0.8} />
      </mesh>
      <Hedgehog />
      <group position={[0.54, -0.79, -0.22]} scale={1.35}>
        {pineLayers.map(({ height, radius, color }) => (
          <group key={height} position={[0, height, 0]}>
            <mesh>
              <coneGeometry args={[radius, 0.4, 14]} />
              <meshStandardMaterial color={color} roughness={0.56} />
            </mesh>
            <mesh position={[0, 0.08, 0]}>
              <coneGeometry args={[radius * 0.68, 0.28, 14]} />
              <meshStandardMaterial color="#e2f5ff" roughness={0.67} />
            </mesh>
          </group>
        ))}
      </group>
      <Snow />
    </>
  )
})
