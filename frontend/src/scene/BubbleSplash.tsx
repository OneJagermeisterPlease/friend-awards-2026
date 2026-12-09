import type { BubbleResources } from './bubbleResources'

const droplets = Array.from({ length: 10 }, (_, index) => {
  const angle = (index / 10) * Math.PI * 2
  const radius = index % 2 ? 0.81 : 1
  return {
    x: Math.cos(angle) * radius,
    y: Math.sin(angle) * radius,
  }
})

export function BubbleSplash({
  resources,
}: {
  resources: BubbleResources['splash']
}) {
  return droplets.map(({ x, y }, index) => (
    <mesh
      key={index}
      position={[x, y, 0]}
      geometry={index % 2 ? resources.small : resources.large}
      material={index % 2 ? resources.pearl : resources.aqua}
      dispose={null}
    />
  ))
}
