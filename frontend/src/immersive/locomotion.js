export function readThumbstick(
  inputSources, handedness, deadZone = 0.18
) {
  const source = Array.from(inputSources ?? []).find(
    item => item.handedness === handedness && item.gamepad
  )

  const gamepad = source?.gamepad
  const axes = gamepad?.axes

  if (!axes) return [0, 0]

  const index = gamepad.mapping === 'xr-standard'
    ? 2 : axes.length === 2 ? 0 : 2

  const rawX = axes[index] ?? 0
  const rawY = axes[index + 1] ?? 0

  if (
    !Number.isFinite(rawX) ||
    !Number.isFinite(rawY)
  ) return [0, 0]

  const magnitude = Math.hypot(rawX, rawY)

  if (magnitude <= deadZone) return [0, 0]

  const strength = Math.min(
    1, (magnitude - deadZone) / (1 - deadZone)
  )

  return [
    rawX / magnitude * strength,
    rawY / magnitude * strength,
  ]
}

export function snapTurn(axis, latched) {
  if (Math.abs(axis) < 0.25) {
    return { angle: 0, latched: false }
  }

  if (latched || Math.abs(axis) < 0.65) {
    return { angle: 0, latched }
  }

  return {
    angle: -Math.sign(axis) * Math.PI / 6,
    latched: true,
  }
}

// Avanza el origen XR un paso. `forward` es la dirección horizontal
// de la mirada (unitaria, [x, z]); `head` su posición mundial [x, z].
// move: [x, y] del joystick izquierdo (y > 0 = hacia atrás).
// turn: x del joystick derecho (x > 0 = girar a la derecha).
// El giro pivota sobre la cabeza para no desplazar al usuario.
export function stepRig(rig, input, dt, options = {}) {
  const { speed = 1.5, turnSpeed = 1.6, limit = 8 } = options
  const { move, turn, forward, head } = input
  const step = Math.min(dt, 0.05)
  const [fx, fz] = forward
  const rx = -fz
  const rz = fx

  let x = rig.x + (-move[1] * fx + move[0] * rx) * speed * step
  let z = rig.z + (-move[1] * fz + move[0] * rz) * speed * step
  let yaw = rig.yaw

  const angle = -turn * turnSpeed * step

  if (angle !== 0) {
    const ox = x - head[0]
    const oz = z - head[1]
    const cos = Math.cos(angle)
    const sin = Math.sin(angle)

    x = head[0] + ox * cos + oz * sin
    z = head[1] - ox * sin + oz * cos
    yaw += angle
  }

  return {
    x: Math.max(-limit, Math.min(limit, x)),
    z: Math.max(-limit, Math.min(limit, z)),
    yaw,
  }
}

// Posición y giro (eje Y) del menú junto al controlador izquierdo:
// sobre la mano y orientado hacia la cabeza, siempre vertical.
export function menuPlacement(hand, head, lift = 0.16) {
  return {
    position: [hand[0], hand[1] + lift, hand[2]],
    yaw: Math.atan2(head[0] - hand[0], head[2] - hand[2]),
  }
}
