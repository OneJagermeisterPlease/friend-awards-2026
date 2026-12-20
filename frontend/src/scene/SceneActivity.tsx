import { useThree } from '@react-three/fiber'
import { useEffect, useState } from 'react'
import { Scene, type Object3D } from 'three'

export function SceneActivity({
  mode = 'always',
  onReady,
  party = false,
}: {
  mode?: 'always' | 'demand'
  onReady?: () => void
  party?: boolean
}) {
  const { gl, scene, camera, setFrameloop, invalidate } = useThree()
  const [error, setError] = useState<unknown>(null)
  if (error) throw error

  useEffect(() => {
    let cancelled = false
    let visible = true
    let ready = !onReady
    const visibility = gl.domElement.style.visibility
    function update() {
      const obscured =
        !party && document.querySelector('dialog.celebration[open]') !== null
      const active =
        ready && visible && !obscured && document.visibilityState === 'visible'
      setFrameloop(active ? mode : 'never')
      if (active) invalidate()
    }
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
      update()
    })
    observer.observe(gl.domElement)
    document.addEventListener('visibilitychange', update)
    window.addEventListener('awards-party-visibility', update)
    update()
    async function warmup() {
      // Компилируем отдельные объекты с теми же источниками света.
      // Между ними отдаём кадр браузеру, не собирая весь прогрев в один таск.
      const objects: Object3D[] = []
      const preview = new Scene().copy(scene, false)
      gl.domElement.style.setProperty('visibility', 'hidden')
      scene.updateMatrixWorld(true)
      scene.traverse((object) => {
        if ('isLight' in object) preview.add(object.clone())
      })
      scene.traverse((object) => {
        if ('material' in object) objects.push(object)
      })
      for (const object of objects) {
        if (cancelled) return
        await gl.compileAsync(object, camera, scene)
        if (cancelled) return
        const mesh = object.clone(false)
        mesh.matrixAutoUpdate = false
        mesh.matrix.copy(object.matrixWorld)
        preview.add(mesh)
        // Первый вызов отрисовки также загружает буферы и таблицы uniform.
        gl.render(preview, camera)
        preview.remove(mesh)
        await new Promise<void>((resolve) => {
          requestAnimationFrame(() => setTimeout(resolve, 0))
        })
      }
      if (cancelled) return
      gl.render(scene, camera)
      gl.domElement.style.setProperty('visibility', visibility)
      ready = true
      update()
      onReady?.()
    }
    if (onReady)
      void warmup().catch((reason: unknown) => {
        if (!cancelled) setError(reason)
      })
    return () => {
      cancelled = true
      gl.domElement.style.setProperty('visibility', visibility)
      observer.disconnect()
      document.removeEventListener('visibilitychange', update)
      window.removeEventListener('awards-party-visibility', update)
    }
  }, [gl, scene, camera, setFrameloop, invalidate, mode, onReady, party])

  return null
}
