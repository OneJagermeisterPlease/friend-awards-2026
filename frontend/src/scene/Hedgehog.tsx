import { hedgehogParts } from './hedgehogResources'

export function Hedgehog({ showFeet = true }: { showFeet?: boolean }) {
  return (
    <group
      position={[-0.14, -0.22, 0.02]}
      rotation={[0, -0.14, 0.06]}
      dispose={null}
    >
      {hedgehogParts
        .filter((part) => showFeet || !part.foot)
        .map((part, index) => (
          <mesh
            key={index}
            geometry={part.geometry}
            material={part.material}
            position={part.position}
            scale={part.scale}
          />
        ))}
    </group>
  )
}
