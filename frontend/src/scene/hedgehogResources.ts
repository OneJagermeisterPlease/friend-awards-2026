import {
  ConeGeometry,
  MeshStandardMaterial,
  MeshPhysicalMaterial,
  Quaternion,
  SphereGeometry,
  Vector3,
  type BufferGeometry,
  type Material,
} from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'

const spineRings = [
  { angle: 0.13, count: 6 },
  { angle: 0.42, count: 10 },
  { angle: 0.72, count: 13 },
  { angle: 1.03, count: 17 },
  { angle: 1.34, count: 19 },
  { angle: 1.66, count: 20 },
]
const up = new Vector3(0, 1, 0)
const spines = spineRings.flatMap(({ angle, count }, ring) =>
  Array.from({ length: count }, (_, index) => {
    const turn = ((index + (ring % 2) * 0.5) / count) * 2 * Math.PI
    const direction = new Vector3(
      Math.sin(angle) * Math.cos(turn),
      Math.sin(angle) * Math.sin(turn),
      -Math.cos(angle),
    )
    return new ConeGeometry(0.083, 0.27, 7)
      .applyQuaternion(new Quaternion().setFromUnitVectors(up, direction))
      .translate(direction.x * 0.54, direction.y * 0.57, direction.z * 0.47)
  }),
)
const spineGeometry = mergeGeometries(spines)
spines.forEach((spine) => spine.dispose())

const bodySphere = new SphereGeometry(1, 36, 24)
const detailSphere = new SphereGeometry(1, 24, 16)
const snoutSphere = new SphereGeometry(1, 30, 20)
const materials = {
  body: new MeshStandardMaterial({ color: '#955022', roughness: 0.55 }),
  spines: new MeshStandardMaterial({ color: '#a15523', roughness: 0.4 }),
  face: new MeshStandardMaterial({ color: '#fabe79', roughness: 0.53 }),
  ears: new MeshStandardMaterial({ color: '#df8b57', roughness: 0.55 }),
  eyes: new MeshPhysicalMaterial({
    color: '#211511',
    roughness: 0.12,
    clearcoat: 1,
  }),
  feet: new MeshStandardMaterial({ color: '#d98151', roughness: 0.56 }),
  snout: new MeshStandardMaterial({ color: '#ffd49d', roughness: 0.51 }),
  nose: new MeshPhysicalMaterial({
    color: '#291913',
    roughness: 0.16,
    clearcoat: 1,
  }),
}
type Part = {
  geometry: BufferGeometry
  material: Material
  position: [number, number, number]
  scale: [number, number, number]
  foot?: boolean
}
export const hedgehogParts: Part[] = [
  {
    geometry: bodySphere,
    material: materials.body,
    position: [0, 0.03, -0.11],
    scale: [0.52, 0.56, 0.48],
  },
  {
    geometry: spineGeometry,
    material: materials.spines,
    position: [0, 0.03, -0.16],
    scale: [1, 1, 1],
  },
  {
    geometry: bodySphere,
    material: materials.face,
    position: [0, 0.02, 0.16],
    scale: [0.43, 0.49, 0.39],
  },
  ...[-1, 1].flatMap((side): Part[] => [
    {
      geometry: detailSphere,
      material: materials.ears,
      position: [side * 0.32, 0.33, 0.17],
      scale: [0.13, 0.15, 0.073],
    },
    {
      geometry: detailSphere,
      material: materials.eyes,
      position: [side * 0.152, 0.12, 0.508],
      scale: [0.071, 0.085, 0.059],
    },
    {
      geometry: detailSphere,
      material: materials.feet,
      position: [side * 0.19, -0.43, 0.26],
      scale: [0.13, 0.074, 0.19],
      foot: true,
    },
  ]),
  {
    geometry: snoutSphere,
    material: materials.snout,
    position: [0, -0.072, 0.477],
    scale: [0.23, 0.16, 0.22],
  },
  {
    geometry: detailSphere,
    material: materials.nose,
    position: [0, -0.018, 0.675],
    scale: [0.095, 0.068, 0.065],
  },
]
