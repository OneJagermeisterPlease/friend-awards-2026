import { Matrix4, Object3D, type Material } from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { hedgehogParts } from './hedgehogResources'

// The cover's exact geometry, colors and surface materials, merged by material.
const base = new Object3D()
base.position.set(-0.14, -0.22, 0.02)
base.rotation.set(0, -0.14, 0.06)
base.updateMatrix()
const transform = new Object3D()
const matrix = new Matrix4()
const grouped = new Map<Material, typeof hedgehogParts>()
for (const part of hedgehogParts) {
  const parts = grouped.get(part.material) ?? []
  parts.push(part)
  grouped.set(part.material, parts)
}
export const partyBatches = [...grouped].map(([material, parts]) => {
  const copies = parts.map((part) => {
    transform.position.fromArray(part.position)
    transform.scale.fromArray(part.scale)
    transform.updateMatrix()
    matrix.multiplyMatrices(base.matrix, transform.matrix)
    return part.geometry.clone().applyMatrix4(matrix)
  })
  const geometry = mergeGeometries(copies)!
  copies.forEach((copy) => copy.dispose())
  return { material, geometry }
})
