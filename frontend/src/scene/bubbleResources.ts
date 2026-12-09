import { MeshBasicMaterial, ShaderMaterial, SphereGeometry } from 'three'
import { bubbleFragmentShader, bubbleVertexShader } from './bubbleShader'

export function createBubbleResources() {
  const shell = new SphereGeometry(1, 32, 24)
  const material = new ShaderMaterial({
    vertexShader: bubbleVertexShader,
    fragmentShader: bubbleFragmentShader,
    transparent: true,
    depthWrite: false,
  })
  const splash = {
    large: new SphereGeometry(0.078, 10, 8),
    small: new SphereGeometry(0.045, 10, 8),
    aqua: new MeshBasicMaterial({ color: '#81eaff' }),
    pearl: new MeshBasicMaterial({ color: '#f5ffff' }),
  }

  return {
    shell,
    material,
    splash,
    dispose() {
      shell.dispose()
      material.dispose()
      Object.values(splash).forEach((resource) => resource.dispose())
    },
  }
}

export type BubbleResources = ReturnType<typeof createBubbleResources>
