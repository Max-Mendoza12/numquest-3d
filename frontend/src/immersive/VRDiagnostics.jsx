import { useRef, useState } from 'react'
import { useFrame } from '@react-three/fiber'
import { Text } from '@react-three/drei'

const DIAG_BUTTON = 5 // Y del controlador izquierdo

const fmt = values => (values ?? []).map(v => v.toFixed(2)).join(', ')

// Diagnóstico TEMPORAL de locomoción VR. Y (izquierdo) lo oculta o muestra.
export default function VRDiagnostics({ diagRef }) {
  const anchor = useRef(null)
  const latch = useRef(false)
  const clock = useRef(0)
  const visible = useRef(true)
  const [text, setText] = useState('Diagnóstico VR…')

  useFrame(({ gl }, delta) => {
    const group = anchor.current
    const diag = diagRef.current
    if (!group || !diag) return

    const view = gl.xr.getCamera()
    const sources = gl.xr.getSession()?.inputSources ?? []
    const left = Array.from(sources).find(s => s.handedness === 'left')

    const pressed = Boolean(left?.gamepad?.buttons?.[DIAG_BUTTON]?.pressed)
    if (pressed && !latch.current) {
      visible.current = !visible.current
      diag.enabled = visible.current
      group.visible = visible.current
    }
    latch.current = pressed

    group.position.setFromMatrixPosition(view.matrixWorld)
    group.quaternion.setFromRotationMatrix(view.matrixWorld)
    group.translateZ(-1.1)
    group.translateY(-0.3)

    clock.current += delta
    if (!diag.enabled || clock.current < 0.25) return
    clock.current = 0

    const names = (diag.sources ?? []).join('\n')
    setText([
      `DIAGNÓSTICO VR (Y: ocultar)`,
      `fuentes: ${diag.sources?.length ?? 0} | frames: ${diag.frames ?? 0}`,
      `cámara XR activa: ${diag.cameraIsXR ? 'sí' : 'NO'}`,
      names,
      `mover (izq): ${fmt(diag.move)}  giro (der): ${fmt([diag.turn ?? 0])}`,
      `origen x,z,giro: ${fmt(diag.rig)}`,
      `cabeza x,y,z: ${fmt(diag.head)}`,
    ].join('\n'))
  })

  return (
    <group ref={anchor}>
      <Text
        fontSize={0.028}
        color="#fde68a"
        anchorX="center"
        anchorY="top"
        maxWidth={1.1}
        textAlign="left"
        renderOrder={2000}
        material-depthTest={false}
        material-depthWrite={false}
        raycast={() => null}
      >
        {text}
      </Text>
    </group>
  )
}
