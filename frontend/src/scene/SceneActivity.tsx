import { useThree } from '@react-three/fiber'
import { useEffect } from 'react'

export function SceneActivity({
  mode = 'always',
}: {
  mode?: 'always' | 'demand'
}) {
  const { gl, setFrameloop, invalidate } = useThree()

  useEffect(() => {
    let visible = true
    function update() {
      const active = visible && document.visibilityState === 'visible'
      setFrameloop(active ? mode : 'never')
      if (active) invalidate()
    }
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
      update()
    })
    observer.observe(gl.domElement)
    document.addEventListener('visibilitychange', update)
    update()
    return () => {
      observer.disconnect()
      document.removeEventListener('visibilitychange', update)
    }
  }, [gl, setFrameloop, invalidate, mode])

  return null
}
