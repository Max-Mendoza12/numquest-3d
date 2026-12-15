import test from 'node:test'
import assert from 'node:assert/strict'

import {
  readThumbstick,
  stepRig,
  menuPlacement,
} from '../src/immersive/locomotion.js'

const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ≠ ${b}`)
const rig = { x: 0, z: 4, yaw: 0 }
const facing = { forward: [0, -1], head: [0, 4] }

test('Joystick izquierdo hacia delante avanza según la mirada', () => {
  const next = stepRig(rig, { ...facing, move: [0, -1], turn: 0 }, 0.05)
  close(next.x, 0)
  assert.ok(next.z < 4)
})

test('Joystick izquierdo hacia atrás retrocede', () => {
  const next = stepRig(rig, { ...facing, move: [0, 1], turn: 0 }, 0.05)
  assert.ok(next.z > 4)
})

test('Desplazamiento lateral es relativo a la mirada', () => {
  const ahead = stepRig(rig, { ...facing, move: [1, 0], turn: 0 }, 0.05)
  assert.ok(ahead.x > 0)

  // Mirando hacia +x, la derecha del usuario es +z
  const east = stepRig(
    rig, { forward: [1, 0], head: [0, 4], move: [1, 0], turn: 0 }, 0.05
  )
  assert.ok(east.z > 4)
  close(east.x, 0)
})

test('Joystick derecho gira y conserva la posición de la cabeza', () => {
  const head = { x: 1, z: 2 }
  const state = { x: 1.5, z: 5, yaw: 0 }
  const next = stepRig(
    state,
    { move: [0, 0], turn: 1, forward: [0, -1], head: [head.x, head.z] },
    0.05
  )

  assert.ok(next.yaw < 0)
  close(
    Math.hypot(next.x - head.x, next.z - head.z),
    Math.hypot(state.x - head.x, state.z - head.z)
  )
})

test('Sin entrada no hay movimiento ni giro', () => {
  assert.deepEqual(
    stepRig(rig, { ...facing, move: [0, 0], turn: 0 }, 0.05), rig
  )
})

test('El movimiento respeta los límites del entorno', () => {
  const next = stepRig(
    { x: 7.99, z: 0, yaw: 0 },
    { forward: [1, 0], head: [0, 0], move: [0, -1], turn: 0 },
    1
  )
  assert.ok(next.x <= 8)
})

test('readThumbstick lee ejes xr-standard de Quest [0,0,x,y]', () => {
  const sources = [
    { handedness: 'left', gamepad: { mapping: 'xr-standard', axes: [0, 0, 0, -1] } },
    { handedness: 'right', gamepad: { mapping: 'xr-standard', axes: [0, 0, 1, 0] } },
  ]
  assert.deepEqual(readThumbstick(sources, 'left'), [0, -1])
  assert.deepEqual(readThumbstick(sources, 'right'), [1, 0])
  assert.deepEqual(readThumbstick([], 'left'), [0, 0])
})

test('El menú se coloca sobre la mano y mira hacia la cabeza', () => {
  const placement = menuPlacement([0.3, 1, 0], [0, 1.6, 1])

  assert.ok(placement.position[1] > 1)
  close(placement.position[0], 0.3)
  // +z del panel apunta hacia la cabeza
  const dx = Math.sin(placement.yaw)
  const dz = Math.cos(placement.yaw)
  assert.ok(dx * (0 - 0.3) + dz * (1 - 0) > 0.9)
})
